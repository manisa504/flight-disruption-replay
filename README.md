# Disruption Replay

**One late aircraft delays the next flight, and then the one after that. This project replays real storm days from federal flight records and measures how much of that delay aircraft swaps could remove.**

[Try the demo](https://disruption-replay.vercel.app) | [Read the story and watch the film](https://manisa504.github.io/flight-disruption-replay/) | [See the results](#the-result) | [See the architecture](#architecture)

[![The demo at 8:15 PM on July 10, 2026, with a map of flights, two delay totals and three swaps](docs/demo.png)](https://disruption-replay.vercel.app)

This is a research demo by Manisha Shah. It is not an operational aviation tool, and no airline or agency endorses it.

## Summary

| Question | Answer |
|---|---|
| What is the business problem? | 41.6% of the delay minutes that US airlines reported from June to September 2026 came from an aircraft that was late from its previous flight. |
| What was built? | A replay of real storm days, a delay simulator, three planners (a simple rule, an optimizer and a Gemini agent), an approval app and a public demo. |
| What was found? | On 20 storm days that were scored once, the optimizer removed 2.45% of the delay. Perfect knowledge of the future would have removed 5.06%. |
| Did the AI agent win? | No. On 10 development days it saved 3.33%, and the optimizer saved 3.41%. |
| What is the main limit? | The savings are simulated. They do not show that software beats an airline's own controllers. |
| What was used? | Python, DuckDB, OR Tools, Gemini, BigQuery, Cloud Run, Terraform, React and GitHub Actions. |

## Why this project exists

**The problem.** An aircraft flies several flights in a day. When a storm makes it late in the morning, its later flights start late too, even in cities with clear skies. In the federal records for June to September 2026, 25.9% of 2.4 million flown flights arrived at least 15 minutes late. On those late flights, 41.6% of the delay minutes came from an aircraft that arrived late from its previous flight.

**The cost.** Airlines for America puts the average cost of one minute of taxi and flight time at [$98.41 in 2025](https://www.airlines.org/dataset/u-s-passenger-carrier-delay-costs/) for US passenger airlines. That figure does not cover waiting at a gate, so this project does not turn its saved minutes into dollars.

**The decision.** An airline operations controller has minutes to act. One option is a swap: the late aircraft and a ready aircraft of the same type trade their remaining flights. A good swap stops the delay. A bad swap moves it to other passengers.

**The gap.** I found nine public airline recovery agents that propose such decisions. Several say they run on synthetic data, and the most complete one says it has measured no airline outcome.

**The question.** How many delay minutes would each method have removed on real storm days, using only what was known at each hour?

### One aircraft's day
Flight 2102 was due to leave Minneapolis at 10:20 AM Eastern time on July 10, 2026. Its aircraft was still flying in from Boston, so it left 133 minutes late. A second aircraft of the same type stood at the same airport. In the simulator, one swap cuts the delay of that departure to 15 minutes.

![Timeline of two Boeing 757-200 aircraft on July 10, 2026, as recorded and with one simulated swap](docs/diagrams/chain.png)

## The result
**Swaps help, but only a little. A Gemini agent was not better than a standard optimizer.** Each figure is the share of all delay minutes that the swaps removed in the simulator.

| Method | 20 held out storm days, scored once | 10 development storm days |
|---|---|---|
| Simple rule | 2.09% | 2.85% |
| Optimizer (OR Tools) | **2.45%** | 3.41% |
| Gemini agent | not tested | 3.33% |
| Perfect foresight, which is not possible in real life | 5.06% | 5.75% |

The optimizer reduced delay on all 20 held out days. It removed 35,655 of 1,452,526 delay minutes with 848 swaps.

Read these limits with the table:
1. **The agent has no held out result.** The model budget was closed before that test. On the development days, the agent and the optimizer were too close to separate.
2. **Predictions were too optimistic.** On the held out days, only 29 percent of the saving that the optimizer predicted came true.
3. **The result depends on where aircraft end the night.** When both aircraft had to end the night at the same airport, the optimizer's saving fell to 0.38 percent.
4. **This does not beat the airline.** The recorded day already includes the airline's own swaps, and every method is compared inside one simulator.
5. **The public data is incomplete.** It has no crew, passenger, seat, gate or maintenance information. All test days come from one airline, Delta, and one summer.

## Architecture
Colour icons mark Google services that this project used. Grey icons mark everything else. The study ran on one computer. The app also ran on Google Cloud for about 15 minutes, where 18 of 19 checks passed, and was then deleted.

![System architecture with public data, a local computer, the Gemini API, a Google Cloud project and the public web](docs/diagrams/system.png)

### How the data moves
Four public sources become prepared tables. The replay then builds each aircraft's day, hides everything that comes later, runs a planner and scores the result.

![Data flow from public sources to prepared tables, replay, results and a temporary Google Cloud copy](docs/diagrams/data-flow.png)

### How the data is controlled
Each stage has a control that you can open in this repository. Raw files never enter Git, and owner names from the FAA registry are never stored.

![Data lifecycle in eight stages: collect, check, clean, store, reveal, use, publish and remove](docs/diagrams/data-lifecycle.png)

### How a delay is calculated
A flight leaves at the latest of three times: its schedule, the time when its aircraft is ready, and the swap notice. Its own delay is then added. When an aircraft arrives too late for its next flight on a storm day, the simulator's median error for that departure is 7.2 minutes and the mean is 20.4 minutes.

![Simulator steps from the scheduled departure to the arrival, which sets when the aircraft is ready again](docs/diagrams/simulator.png)

## How the Gemini agent works
The model proposes, code checks and calculates, and a person approves. In the scored tests, code approved every legal swap so that the test could be repeated.

![Decision flow across Python code, Gemini and the controller](docs/diagrams/decision.png)

### Planning one hour
The agent has four tools: `get_state`, `list_swaps`, `test_plan` and `submit_plan`. It has at most six steps for each hour. Code rejects a proposed swap that is not on the checked list, that uses an aircraft twice, or that is over the hourly limit. When a reason has a number that no tool returned, code replaces it with its own reason.

![Sequence of twelve messages between the replay code, the agent code, the Gemini API, the swap rules and the saved plan](docs/diagrams/agent-sequence.png)

On the development days the agent made 150 hourly decisions. A legal swap existed in 135 of them, and the agent returned a valid plan every time. It chose the same swaps as the optimizer in 60. The runs used 2.4 million tokens and cost about $6.

### Approving one swap

![Sequence of fourteen messages between a controller, the app page, Cloud Run, BigQuery and the simulator](docs/diagrams/approval-sequence.png)

## How the test stays honest
The metrics and the 20 held out days were committed before the test, and the code refuses to run it twice. Every method has the same facts, forecasts and limits. A leakage test checks that no planner sees a fact before its time.

![Evaluation design: 122 days sorted into normal, storm and other days, with 20 held out storm days](docs/diagrams/evaluation.png)

## Design decisions and their cost

| Decision | Reason | Cost |
|---|---|---|
| Code calculates every number. | The model cannot invent a saving. | The agent cannot suggest any fix other than a listed swap. |
| All methods run in one simulator. | The swaps are the only difference between methods. | The project cannot say how a swap would have ended in real life. |
| The final test ran once. | Repeated tuning cannot improve the final score. | The agent was not ready within the budget and has no result there. |
| The study runs locally in DuckDB. | It costs nothing and is easy to repeat. | BigQuery and Cloud Run were proven only in one short run. |
| The public demo uses stored results. | It needs no server, login or model. | A visitor sees one day and cannot start a new plan. |

## How it was built
Claude Code built the project one gate at a time from a written specification. I approved each gate before anything was deployed, published or pushed.

![Delivery from the specification to tests, approval, Google Cloud, GitHub and Vercel](docs/diagrams/delivery.png)

| Practice | Evidence |
|---|---|
| Requirements first | [specs/spec.md](specs/spec.md) and [specs/tasks.md](specs/tasks.md) |
| Tests that name their requirement | [tests](tests), run by GitHub Actions on every push |
| Infrastructure as code | [infra](infra): Terraform created 33 resources and deleted the same 33 |
| Cost control | A budget alert came first. BigQuery refused queries above 50 MB. [Model spending](src/disruption_replay/spend.py) had a hard limit. |
| Least access | The app's account could read the tables and was refused when it tried to delete rows. |
| Accessible page | Captions, text for each diagram, keyboard focus and a button that stops all motion |

## What did not work
1. **The agent was not better than the optimizer.** The result is published as it was measured.
2. **One promising swap saved nothing.** It was predicted to save 336 minutes. One flight left 170 minutes earlier, and another left 170 minutes later.
3. **The first results were wrong.** The simulator let an overdue flight leave before its swap was decided. Those figures were withdrawn, and a test now covers the error.
4. **The Google Cloud login refused the owner.** Google's managed login admits only accounts inside the project's organization. This was not fixed, so no person used the app there.
5. **The weather outlook improved little.** See the next section.

## The weather outlook
A second, smaller model estimates the share of departures that will leave at least 15 minutes late in the next 24 hours at Atlanta, Minneapolis and Detroit. On a full test year it missed the hourly share by 10.07 points on average, against 10.69 for the usual rate. It is more useful for spotting bad hours: when it said 40 percent or more, 47.8 percent of flights left late, against a usual 27.6 percent.

## What was finished

| Part | Status | Report |
|---|---|---|
| Data audit of 2.4 million flights | Finished | [gate0](reports/gate0.md) |
| Simulator and its error | Finished | [gate1](reports/gate1.md) |
| Simple rule and optimizer | Finished | [gate2](reports/gate2.md) |
| Gemini agent | Finished, development days only | [gate3](reports/gate3.md) |
| Held out test | Finished, run once | [gate4](reports/gate4.md) |
| Weather outlook | Finished | [gate5](reports/gate5.md) |
| Google Cloud | Ran once, was checked and was then deleted. Signing in as the owner failed and was not fixed. | [gate6](reports/gate6.md) |
| Public demo | Live | [gate7](reports/gate7.md) |
| Project story | Live | [gate8](reports/gate8.md) |
| Film, 3:55 with sound | Finished | [gate9](reports/gate9.md) |

A side study predicts the delays of the storm of December 20, 2026 at Portland and Seattle. It will be scored when the federal records for that month are published. See [reports/winter.md](reports/winter.md).

## Run it yourself
The tests need Python 3.11 or later. Tests that need the federal data are skipped when it is missing.

```
pip install -e ".[dev,cloud]"
pytest
```

The demo needs Node.js and no other data.

```
cd demo
npm install
npm run dev
```

To rebuild the results, download the data and load it first. This takes several gigabytes of disk space.

```
python -m disruption_replay.download
python -m disruption_replay.audit
python -m disruption_replay.validate
python -m disruption_replay.compare
python -m disruption_replay.gate3
```

Then `python -m disruption_replay.review 2026-07-10` lets you approve or reject each swap yourself. The Google Cloud setup and its teardown command are described in [infra/README.md](infra/README.md).

The project story is a plain page in [site](site). It is published at https://manisa504.github.io/flight-disruption-replay/.

## Where to look
1. [specs/evaluation.md](specs/evaluation.md) holds the metrics and test days that were fixed in advance.
2. [src/disruption_replay/simulator.py](src/disruption_replay/simulator.py), [planners.py](src/disruption_replay/planners.py) and [agent.py](src/disruption_replay/agent.py) hold the core of the project.
3. [reports](reports) holds one report for each part, with what failed. [business_case.json](reports/business_case.json) holds the delay figures at the top of this page.
4. [architecture/replay.drawio](architecture/replay.drawio) holds all ten diagrams. Run `python architecture/build_diagrams.py` to draw them again.
5. [demo](demo) holds the public demo, and [site](site) holds the story page.

## Data sources
Flight records come from the Bureau of Transportation Statistics. Aircraft types come from the FAA registry. Observed weather and past airport forecasts come from the Iowa Environmental Mesonet. Forecasts for the weather outlook come from [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0). The cost of a delay minute comes from Airlines for America. [specs/data.md](specs/data.md) lists the terms and limits of each source.

The diagrams use the official Google Cloud icons and Google's Material Symbols (Apache License 2.0).
