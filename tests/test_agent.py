"""Agent safety tests. A scripted model stands in for Gemini, so no test calls the cloud."""
import json

import pytest
from test_planners import day  # noqa: F401  (shared fixture)
from test_simulator import PARAMS

from disruption_replay.agent import LIMITS_NOTE, MAX_STEPS, Agent, Call, Session, reason_is_supported, save_plan, stored_planner
from disruption_replay.planners import MAX_PER_HOUR, optimizer, replay
from disruption_replay.review import reviewer
from disruption_replay.simulator import Swap, simulate
from disruption_replay.spend import Ledger
from disruption_replay.view import view_at


def scripted(*steps):
    """A model that sends fixed tool calls, then stops."""
    class Chat:
        def __init__(self):
            self.left = list(steps)

        def send(self, results, last=False):
            return (self.left.pop(0) if self.left else []), 10, 0.0
    return Agent(Chat)


def submit(*swaps):
    return [Call("submit_plan", {"swaps": [{"swap_id": i, "reason": r} for i, r in swaps]})]


def test_fr_04_agent_plans_through_tools(day):
    agent = scripted([Call("get_state", {})], [Call("list_swaps", {})], [Call("test_plan", {"swap_ids": ["S1"]})],
                     submit(("S1", "The aircraft is late.")))
    out = replay(day, agent, PARAMS)
    assert [x["swap"] for x in out["log"] if x["applied"]] == [Swap(720, 2, 5)]
    first = next(r for r in agent.records if r["plan"])
    assert first["calls"] == ["get_state", "list_swaps", "test_plan", "submit_plan"] and first["plan"][0]["reason_by"] == "model"


@pytest.mark.parametrize("swaps,problem", [
    ([("S99", "x")], "not a legal swap"), ([("2,7", "x")], "not a legal swap"),
    ([("S1", "Late."), ("S1", "Late.")], "aircraft is already in this plan")])
def test_invalid_proposals_are_rejected_and_logged(day, swaps, problem):
    agent = scripted(submit(*swaps))
    out = replay(day, agent, PARAMS)
    problems = [x["problem"] for r in agent.records for x in r["rejected"]]
    assert problem in problems and len([x for x in out["log"] if x["applied"]]) <= 1


def test_no_invalid_swap_can_enter_the_replay(day):
    """Try every pair of flights as a proposal. Only the known legal swap may pass."""
    ids = sorted(day.flights)
    for a in ids:
        for b in ids:
            for now in (720, 780, 840):
                planner = lambda view, params, used: [Swap(view["now"], a, b)] if view["now"] == now else []
                for x in replay(day, planner, PARAMS)["log"]:
                    if x["applied"]:
                        fa, fb = day.flights[a], day.flights[b]
                        assert fa.origin == fb.origin and day.groups[fa.tail] == day.groups[fb.tail] and fa.tail != fb.tail


@pytest.mark.parametrize("call", [Call("delete_flight", {}), Call("test_plan", {"wrong": 1}), Call("submit_plan", {"swaps": ["S1"]}),
                                  Call("__init__", {}), Call("test_plan", {"swap_ids": None})])
def test_bad_tool_calls_return_an_error(day, call):
    session = Session(view_at(day, 720), PARAMS, {})
    assert "error" in session.call(call.name, call.args) and session.rejected


def test_step_limit_stops_a_model_that_never_submits(day):
    agent = scripted(*[[Call("get_state", {})]] * 50)
    assert not replay(day, agent, PARAMS)["log"]
    assert max(r["steps"] for r in agent.records) == MAX_STEPS
    assert "step limit reached" in {r["outcome"] for r in agent.records}


def test_a_reason_with_an_invented_number_is_replaced_by_code(day):
    agent = scripted(submit(("S1", "This saves 9999 minutes.")))
    replay(day, agent, PARAMS)
    entry = next(p for r in agent.records for p in r["plan"])
    assert entry["reason_by"] == "code" and "9999" not in entry["reason"]
    assert not reason_is_supported("Saves 31 minutes", {"predicted_minutes_saved": 310})


def test_fr_06_every_plan_states_its_limits(day):
    agent = scripted(submit(("S1", "Late.")))
    replay(day, agent, PARAMS)
    assert all(r["limits"] == LIMITS_NOTE for r in agent.records)
    assert "crew" in LIMITS_NOTE and "passenger" in LIMITS_NOTE


def test_ac_02_tools_show_nothing_from_the_future(day):
    from dataclasses import replace
    later = {i: replace(f, extra=f.extra + 45) if simulate(day)[i][0] > 720 else f for i, f in day.flights.items()}
    other = replace(day, flights=later)
    ask = lambda d: [Session(view_at(d, 720), PARAMS, {}).call(n, a) for n, a in
                     [("get_state", {}), ("list_swaps", {}), ("test_plan", {"swap_ids": ["S1"]})]]
    assert simulate(other) != simulate(day) and ask(other) == ask(day)


def test_fr_05_a_stored_plan_gives_the_same_result(day, tmp_path):
    agent = scripted(submit(("S1", "Late.")))
    first = replay(day, agent, PARAMS)
    save_plan(tmp_path / "plan.json", "2026-07-01", "scripted", agent.records)
    again = replay(day, stored_planner(tmp_path / "plan.json"), PARAMS)
    assert first["log"] and (first["log"], first["times"]) == (again["log"], again["times"])


@pytest.mark.parametrize("answer,applied", [("y", True), ("n", False), ("", False), ("maybe", False)])
def test_fr_07_a_person_decides_each_swap(day, answer, applied):
    log = []
    out = replay(day, optimizer, PARAMS, approve=reviewer(PARAMS, lambda q: answer, lambda t: None, log))
    assert log and log[0]["approved"] is applied
    assert any(x["applied"] for x in out["log"]) is applied


def test_the_last_step_is_marked_and_steps_left_are_shown(day):
    seen = []

    class Chat:
        def send(self, results, last=False):
            seen.append((last, results and results[0][1]["steps_left"]))
            return [Call("get_state", {})], 0, 0.0
    Agent(Chat)(view_at(day, 720), PARAMS, {})
    assert [x[0] for x in seen] == [False] * (MAX_STEPS - 1) + [True]
    assert [x[1] for x in seen] == [None, *range(MAX_STEPS - 1, 0, -1)]


def test_gemini_chat_sends_tool_results_back(day, tmp_path):
    pytest.importorskip("google.genai")
    from types import SimpleNamespace

    from google.genai import types

    from disruption_replay.agent import GeminiChat
    sent = []

    def generate_content(model, contents, config):
        sent.append((len(contents), config))
        call = ("get_state", {}) if len(sent) == 1 else ("submit_plan", {"swaps": []})
        part = types.Part(function_call=types.FunctionCall(name=call[0], args=call[1]))
        return types.GenerateContentResponse(candidates=[types.Candidate(content=types.Content(role="model", parts=[part]))])
    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    ledger = Ledger(tmp_path / "spend.json", limit=1.0)
    agent = Agent(lambda: GeminiChat(client, "gemini-3.8-flash", ledger))
    agent(view_at(day, 720), PARAMS, {})
    assert agent.records[0]["outcome"] == "plan submitted" and [n for n, _ in sent] == [1, 3]
    assert len(sent[0][1].tools[0].function_declarations) == 4


def test_gemini_settings_prefer_the_key_and_name_what_is_missing():
    from disruption_replay.agent import gemini_settings
    assert gemini_settings({"GEMINI_API_KEY": "k", "GEMINI_MODEL": "m", "GOOGLE_CLOUD_PROJECT": "p"}) == {"vertexai": False, "api_key": "k"}
    with pytest.raises(SystemExit, match="GOOGLE_CLOUD_LOCATION"):
        gemini_settings({"GEMINI_MODEL": "m", "GOOGLE_CLOUD_PROJECT": "p"})


@pytest.mark.parametrize("name, code, tries", [("ReadTimeout", None, 2), ("ServerError", 503, 2), ("ClientError", 402, 1)])
def test_only_busy_or_slow_requests_are_sent_again(monkeypatch, name, code, tries):
    types = pytest.importorskip("google.genai.types")
    from disruption_replay import agent
    monkeypatch.setattr(agent.time, "sleep", lambda s: None)
    error, seen = type(name, (Exception,), {"code": code}), []

    class Client:
        class models:
            @staticmethod
            def generate_content(**request):
                seen.append(request)
                if len(seen) == 1:
                    raise error()
                return "reply"

    class Free:
        def check(self, model):
            pass
    chat = agent.GeminiChat(Client, "m", Free())
    if tries == 1:
        with pytest.raises(error):
            chat.ask()
    else:
        assert chat.ask(["submit_plan"]) == "reply"
        assert seen[1]["config"].tool_config.function_calling_config.allowed_function_names == ["submit_plan"]
    assert len(seen) == tries
