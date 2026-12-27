<p align="center"><a href="https://disruption-replay.vercel.app"><img src="docs/media/banner.jpg" width="100%" alt="Disruption Replay. One late aircraft delays the next flight. 41.6% of US delay minutes from June to September 2026 came from late aircraft. 20 real storm days were held out and scored once. The optimizer removed 2.45% of simulated delay."></a></p>

<p align="center">
<a href="https://disruption-replay.vercel.app"><img src="docs/media/button-app.png" height="46" alt="Open the live app"></a>&nbsp;
<a href="https://manisa504.github.io/flight-disruption-replay/"><img src="docs/media/button-story.png" height="46" alt="Read the story"></a>&nbsp;
<a href="https://manisa504.github.io/flight-disruption-replay/#film"><img src="docs/media/button-film.png" height="46" alt="Watch the film"></a>
</p>

<p align="center"><a href="https://github.com/manisa504/flight-disruption-replay/actions/workflows/ci.yml"><img src="https://github.com/manisa504/flight-disruption-replay/actions/workflows/ci.yml/badge.svg" alt="Status of the tests"></a></p>

# Disruption Replay

**This project replays real storm days from federal flight records. It measures how much delay an airline could remove by swapping aircraft, and it tests whether an AI agent chooses those swaps better than a standard optimizer.**

*Research demo by Manisha Shah. It is not an operational aviation tool, and no airline or agency endorses it.*

## The live app
**Try it here: [https://disruption-replay.vercel.app](https://disruption-replay.vercel.app).** It is public and needs no login.

<p align="center"><a href="https://disruption-replay.vercel.app"><img src="docs/media/app.gif" width="100%" alt="Recording of the live app. The clock moves through July 10, 2026 while aircraft cross a map of the United States. Three swaps are switched on, and the delay total with swaps falls below the total with no action."></a></p>

The recording shows Delta's real flights on July 10, 2026. Each time the agent proposes a swap, the visitor switches it on, and the simulator counts the minutes. The results were calculated in advance, so the app calls no model.

<table>
<tr>
<td width="50%"><a href="https://disruption-replay.vercel.app"><img src="docs/media/app-test.png" alt="The Full test tab of the app, with the results of every method"></a></td>
<td width="50%"><a href="https://disruption-replay.vercel.app"><img src="docs/media/app-outlook.png" alt="The Weather outlook tab of the app, with the expected share of late departures at three hubs"></a></td>
</tr>
<tr>
<td><b>Full test.</b> It compares every method and shows the agent's missing result.</td>
<td><b>Weather outlook.</b> It shows a saved forecast of late departures at three hubs.</td>
</tr>
<tr>
<td colspan="2"><a href="https://disruption-replay.vercel.app"><img src="docs/media/app-aircraft.png" alt="The timeline of the six aircraft in the three swaps, with late flights in orange and swapped flights outlined in blue"></a></td>
</tr>
<tr>
<td colspan="2"><b>Aircraft timeline.</b> Orange flights left late. A blue outline marks a flight that a swap moved to another aircraft.</td>
</tr>
</table>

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

> **Swaps help, but only a little. The Gemini agent was not better than a standard optimizer.**

Each figure is the share of all delay minutes that the swaps removed in the simulator.

| Method | 20 held out storm days, scored once | 10 development storm days |
|---|---|---|
| Simple rule | 2.09% | 2.85% |
| Optimizer (OR Tools) | **2.45%** | 3.41% |
| Gemini agent | not tested | 3.33% |
| Perfect foresight, which is not possible in real life | 5.06% | 5.75% |

The optimizer reduced delay on all 20 held out days. It removed 35,655 of 1,452,526 delay minutes with 848 swaps.

**Read these limits with the table:**
1. **The agent has no held out result.** The model budget was closed before that test. On the development days, the agent and the optimizer were too close to separate.
2. **Predictions were too optimistic.** On the held out days, only 29 percent of the saving that the optimizer predicted came true.
3. **The result depends on where aircraft end the night.** When both aircraft had to end the night at the same airport, the optimizer's saving fell to 0.38 percent.
4. **This does not beat the airline.** The recorded day already includes the airline's own swaps, and every method is compared inside one simulator.
5. **The public data is incomplete.** It has no crew, passenger, seat, gate or maintenance information. All test days come from one airline, Delta, and one summer.


## How a replay works

<table>
<tr>
<td width="50%"><img src="docs/media/storm.gif" width="100%" alt="A storm forms over a hub airport"><br><b>1. Start with a real storm day.</b> The code rebuilds the day of every aircraft from federal records.</td>
<td width="50%"><img src="docs/media/chain.gif" width="100%" alt="Late flights spread from one airport to others"><br><b>2. Hide everything that comes later.</b> At each hour, a method sees only what was known then.</td>
</tr>
<tr>
<td><img src="docs/media/swap.gif" width="100%" alt="Two aircraft trade their next flights"><br><b>3. Check each proposed swap.</b> Both aircraft need the same type, the same airport and 30 minutes of notice.</td>
<td><img src="docs/media/compare.gif" width="100%" alt="Two maps show the day without and with swaps"><br><b>4. Count the minutes.</b> The simulator plays the day with and without the swaps.</td>
</tr>
</table>

These four clips come from the project film and show sample data. [Watch the whole film with sound](https://manisa504.github.io/flight-disruption-replay/#film), which lasts 3 minutes and 55 seconds:

<p align="center"><a href="https://manisa504.github.io/flight-disruption-replay/#film"><img src="docs/media/film.jpg" width="80%" alt="Play the project film"></a></p>

## Architecture

<table><tr>
<td align="center" width="12%"><img src="architecture/icons/google/bigquery.svg" width="40" alt=""><br><sub>BigQuery</sub></td>
<td align="center" width="12%"><img src="architecture/icons/google/run.svg" width="40" alt=""><br><sub>Cloud Run</sub></td>
<td align="center" width="12%"><img src="architecture/icons/google/storage.svg" width="40" alt=""><br><sub>Cloud Storage</sub></td>
<td align="center" width="12%"><img src="architecture/icons/google/ai.svg" width="40" alt=""><br><sub>Gemini API</sub></td>
<td align="center" width="12%"><img src="architecture/icons/google/iap.svg" width="40" alt=""><br><sub>Identity Aware Proxy</sub></td>
<td align="center" width="12%"><img src="architecture/icons/google/build.svg" width="40" alt=""><br><sub>Cloud Build</sub></td>
<td align="center" width="12%"><img src="architecture/icons/google/registry.svg" width="40" alt=""><br><sub>Artifact Registry</sub></td>
<td align="center" width="12%"><img src="architecture/icons/google/logging.svg" width="40" alt=""><br><sub>Cloud Logging</sub></td>
</tr></table>

The study ran on one computer with Python, DuckDB and OR Tools. The app also ran on Google Cloud for about 15 minutes, where 18 of 19 checks passed, and was then deleted. The public app is built with React and runs on Vercel. In the diagrams, colour icons mark Google services and grey icons mark everything else.

![System architecture with public data, a local computer, the Gemini API, a Google Cloud project and the public web](docs/diagrams/system.png)

### How the data moves
Four public sources become prepared tables. The replay then builds each aircraft's day, hides everything that comes later, runs a planner and scores the result.

![Data flow from public sources to prepared tables, replay, results and a temporary Google Cloud copy](docs/diagrams/data-flow.png)


<details>
<summary><b>Data lifecycle: how the data is controlled</b></summary>
<br>

Each stage has a control that you can open in this repository. Raw files never enter Git, and owner names from the FAA registry are never stored.

![Data lifecycle in eight stages: collect, check, clean, store, reveal, use, publish and remove](docs/diagrams/data-lifecycle.png)

</details>

<details>
<summary><b>Simulator: how a delay is calculated</b></summary>
<br>

A flight leaves at the latest of three times: its schedule, the time when its aircraft is ready, and the swap notice. Its own delay is then added. When an aircraft arrives too late for its next flight on a storm day, the simulator's median error for that departure is 7.2 minutes and the mean is 20.4 minutes.

![Simulator steps from the scheduled departure to the arrival, which sets when the aircraft is ready again](docs/diagrams/simulator.png)

</details>

## How the Gemini agent works
The model proposes, code checks and calculates, and a person approves. In the scored tests, code approved every legal swap so that the test could be repeated.

![Decision flow across Python code, Gemini and the controller](docs/diagrams/decision.png)

### Planning one hour
The agent has four tools: `get_state`, `list_swaps`, `test_plan` and `submit_plan`. It has at most six steps for each hour. Code rejects a proposed swap that is not on the checked list, that uses an aircraft twice, or that is over the hourly limit. When a reason has a number that no tool returned, code replaces it with its own reason.

![Sequence of twelve messages between the replay code, the agent code, the Gemini API, the swap rules and the saved plan](docs/diagrams/agent-sequence.png)

On the development days the agent made 150 hourly decisions. A legal swap existed in 135 of them, and the agent returned a valid plan every time. It chose the same swaps as the optimizer in 60. The runs used 2.4 million tokens and cost about $6.


<details>
<summary><b>Approval sequence: how a person approves one swap</b></summary>
<br>

![Sequence of fourteen messages between a controller, the app page, Cloud Run, BigQuery and the simulator](docs/diagrams/approval-sequence.png)

</details>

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

<details>
<summary><b>The weather outlook and the winter side study</b></summary>
<br>

A second, smaller model estimates the share of departures that will leave at least 15 minutes late in the next 24 hours at Atlanta, Minneapolis and Detroit. On a full test year it missed the hourly share by 10.07 points on average, against 10.69 for the usual rate. It is more useful for spotting bad hours: when it said 40 percent or more, 47.8 percent of flights left late, against a usual 27.6 percent.

A side study predicts the delays of the storm of December 20, 2026 at Portland and Seattle. It will be scored when the federal records for that month are published. See [reports/winter.md](reports/winter.md).

</details>

<details>
<summary><b>Run it yourself</b></summary>
<br>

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

</details>

## Where to look
1. [specs/evaluation.md](specs/evaluation.md) holds the metrics and test days that were fixed in advance.
2. [src/disruption_replay/simulator.py](src/disruption_replay/simulator.py), [planners.py](src/disruption_replay/planners.py) and [agent.py](src/disruption_replay/agent.py) hold the core of the project.
3. [reports](reports) holds one report for each part, with what failed. [business_case.json](reports/business_case.json) holds the delay figures at the top of this page.
4. [docs/make_media.py](docs/make_media.py) records the app for this page, and [architecture/replay.drawio](architecture/replay.drawio) holds all ten diagrams. Run `python architecture/build_diagrams.py` to draw them again.
5. [demo](demo) holds the public demo, and [site](site) holds the story page.

## Data sources
Flight records come from the Bureau of Transportation Statistics. Aircraft types come from the FAA registry. Observed weather and past airport forecasts come from the Iowa Environmental Mesonet. Forecasts for the weather outlook come from [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0). The cost of a delay minute comes from Airlines for America. [specs/data.md](specs/data.md) lists the terms and limits of each source.

The banner background is an illustration made with AI. The diagrams use the official Google Cloud icons and Google's Material Symbols (Apache License 2.0).
