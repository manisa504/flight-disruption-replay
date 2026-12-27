"""Gates 8 and 9: the story page and the second half of the film show measured numbers with their limits."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "video"))
import narrate  # noqa: E402

PAGE = (ROOT / "site" / "index.html").read_text()
TEXT = re.sub(r"\s+", " ", re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", PAGE, flags=re.S))
RESULTS = json.loads((ROOT / "demo" / "src" / "results.json").read_text())
DAY = json.loads((ROOT / "demo" / "src" / "replay.json").read_text())
SCRIPT = json.loads((ROOT / "video" / "solution.json").read_text())
SPOKEN = " ".join(c["text"] for c in SCRIPT)
NAMES = {"simple_rule": "Simple rule", "optimizer": "Optimizer", "agent": "Gemini agent", "perfect_foresight": "Perfect foresight"}


def test_t801_table_equals_the_results_of_the_demo():
    for method, name in NAMES.items():
        row = re.search(rf"<tr[^>]*><th scope=\"row\">{name}.*?</tr>", PAGE)[0]
        want = [RESULTS[p]["methods"].get(method, {}).get("saved_pct_of_all") for p in ("held_out", "development")]
        assert re.findall(r"--v:([\d.]+)\"></i>([\d.]+)%", row) == [(f"{v:.2f}",) * 2 for v in want if v is not None]
        assert ("Not tested" in row) == (None in want)


def test_t802_order_is_problem_then_result_with_limit_then_diagrams():
    places = [PAGE.index(s) for s in ('id="why"', "25.9%", 'id="day"', "chain.svg", "2.45%", "Read this with the numbers", "0.38%", 'id="film"', "data-flow.svg", "agent-sequence.svg", "evaluation.svg", "system.svg", "delivery.svg")]
    assert places == sorted(places)
    assert "not an operational aviation tool" in TEXT and "No airline, agency or employer endorses it" in TEXT


def test_t802_business_numbers_equal_the_measured_ones():
    case = json.loads((ROOT / "reports" / "business_case.json").read_text())["all_reporting_airlines"]
    readme = (ROOT / "README.md").read_text()
    assert case["flown_flights"] // 100_000 == 23 and 24 < case["late_arrivals_pct"] < 27
    for text in (f"{case['late_aircraft_pct']}%", f"{case['late_arrivals_pct']}%", "$98.41"):
        assert text in TEXT and text in readme, text


def test_t804_ten_diagrams_are_on_the_page_and_in_the_readme():
    pages = re.findall(r'<diagram id="([^"]+)"', (ROOT / "architecture" / "replay.drawio").read_text())
    readme = (ROOT / "README.md").read_text()
    assert len(pages) == 10
    for name in pages:
        assert f'src="media/{name}.svg"' in PAGE and f"docs/diagrams/{name}.png" in readme, name
        assert (ROOT / "docs" / "diagrams" / f"{name}.png").exists()


def test_t803_every_local_file_exists_and_the_demo_is_linked():
    for name in set(re.findall(r'(?:src|href|poster)="([^"#:]+)"', PAGE)):
        assert (ROOT / "site" / name).exists(), name
    assert "https://disruption-replay.vercel.app" in PAGE and "https://github.com/manisa504/flight-disruption-replay" in PAGE
    assert set(re.findall(r'href="#([^"]+)"', PAGE)) <= set(re.findall(r'id="([^"]+)"', PAGE))


def test_story_numbers_come_from_the_replayed_day_and_the_reports():
    first, failed = DAY["swaps"][0], DAY["swaps"][2]
    flight, other = DAY["flights"][first["late"]], DAY["flights"][first["other"]]
    clock = lambda m: f"{(m - 240) // 60 % 12 or 12:.0f}:{m % 60:02.0f} {'AM' if m - 240 < 720 else 'PM'}"  # noqa: E731
    for text in (f"flight {flight[0]}", clock(flight[3]), clock(flight[5][0]), clock(other[3]), f"{-first['leaves'][0]} minutes earlier",
                 f"{failed['predicted']} minutes", f"{failed['leaves'][1]} minutes later"):
        assert text in TEXT, text
    gate1, gate4, gate5 = ((ROOT / "reports" / f"gate{n}.md").read_text() for n in (1, 4, 5))
    assert "7.2 minutes" in gate1 and "20.4 minutes" in gate1 and "29 percent" in gate4 and "0.38" in gate4 and "10.07" in gate5 and "10.69" in gate5


def test_t906_second_half_says_only_measured_numbers():
    held, development = RESULTS["held_out"], RESULTS["development"]
    assert held["methods"]["optimizer"]["days_better"] == held["days"] == 20 and "cut delay on all twenty days" in SPOKEN
    assert abs(held["methods"]["optimizer"]["saved_pct_of_all"] - 2.5) < .1 and "two and a half percent" in SPOKEN
    assert abs(held["methods"]["perfect_foresight"]["saved_pct_of_all"] - 5) < .1 and "about five percent" in SPOKEN
    assert development["days"] == 10 and "agent" not in held["methods"] and "not tested on those days" in SPOKEN
    half_past_eight = DAY["clock"].index(20 * 60 + 30 + 240)
    assert DAY["overdue"][half_past_eight] == 145 and "one hundred and forty-five flights" in SPOKEN
    assert "ATL" in DAY["storm"][DAY["clock"].index(16 * 60 + 240)] and "At four in the afternoon" in SPOKEN
    assert DAY["swaps"][2]["predicted"] > 300 and DAY["swaps"][2]["actual"] == 0 and "more than five hours" in SPOKEN
    assert "simulator, and not from an airline" in SPOKEN and "research demo" in SPOKEN


def test_t906_second_half_is_labelled_and_its_clips_do_not_overlap():
    film = (ROOT / "video" / "solution.html").read_text()
    assert film.count("Illustration made with AI") == len(json.loads((ROOT / "video" / "shots.json").read_text())["shots"])
    ends = [c["start"] + c["room"] for c in SCRIPT]
    assert all(end <= after["start"] for end, after in zip(ends, SCRIPT[1:])) and 100 < ends[-1] < 125
    cues = narrate.cues(SCRIPT, [c["room"] for c in SCRIPT])
    assert " ".join(t for _, _, t in cues) == SPOKEN


def test_t907_one_film_starts_with_music_and_lowers_it_for_the_voice():
    script = narrate.whole_script()
    assert len(script) == 22 and script[0]["start"] >= narrate.OPENING
    assert all(a["start"] + a["room"] <= b["start"] for a, b in zip(script, script[1:]))
    assert "first film" not in SPOKEN and PAGE.count("<video controls") == 1
    curve = narrate.ducking(script, [c["room"] for c in script]).replace("clip(", "clamp(")
    volume = lambda t: eval(curve, {"t": t, "min": min, "clamp": lambda v, a, b: max(a, min(b, v))})  # noqa: E731, S307
    assert volume(2) == 1 and abs(volume(script[0]["start"] + 1) - narrate.DUCK) < 1e-9


def test_music_plan_has_no_words_to_sing():
    plan = json.loads((ROOT / "video" / "music.json").read_text())["chunks"]
    assert {c["text"] for c in plan} == {"[Instrumental]"} and all("vocals" in c["negative_styles"] for c in plan)
    assert abs(sum(c["duration_ms"] for c in plan) / 1000 - 235) < 3


def test_captions_hold_every_spoken_word():
    shown = [line for line in (ROOT / "site" / "media" / "captions.vtt").read_text().splitlines()[1:] if line and "-->" not in line]
    assert " ".join(shown) == " ".join(c["text"] for c in narrate.whole_script())


def test_page_and_scripts_hold_no_key():
    for path in [*(ROOT / "video").glob("*.*"), *(ROOT / "site").glob("*.*")]:
        if path.suffix in {".py", ".html", ".json", ".css", ".md"}:
            assert not re.search(r"sk_[0-9a-f]{20}|[0-9a-f-]{36}:[0-9a-f]{40}", path.read_text()), path
