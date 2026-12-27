# Disruption Replay

**When a storm hits an airline hub, one late aircraft makes the next flight late, and then the one after that. This project measures how much of that delay aircraft swaps could remove, on real storm days.**

[Try the demo](https://disruption-replay.vercel.app), or [read the story and watch the film](https://manisa504.github.io/flight-disruption-replay/). Neither needs a login.

[![The demo at 8:15 PM on July 10, 2026, with a map of flights, two delay totals and three swaps](docs/demo.png)](https://disruption-replay.vercel.app)

This is a research demo by Manisha Shah. It is not an operational aviation tool, and no airline or agency endorses it.

## The problem
An airline operations controller has minutes to decide what to do when an aircraft runs late. One option is a swap: a late aircraft and a ready aircraft of the same type trade their remaining flights.

I found nine public airline recovery agents that propose such decisions. Several say they run on synthetic data, and the most complete one says it has measured no airline outcome. This project replays real days from federal flight records, gives each method only what was known at that hour, and counts the delay minutes.

## The result
**Swaps help, but only a little. A Gemini agent was not better than a standard optimizer.**

| Method | 20 held out storm days, scored once | 10 development storm days |
|---|---|---|
| Simple rule | 2.09% less delay | 2.85% |
| Optimizer (OR Tools) | **2.45%** | 3.41% |
| Gemini agent | not tested | 3.33% |
| Perfect foresight, which is not possible in real life | 5.06% | 5.75% |

Read these limits with the table:
1. **The agent has no held out result.** The model budget was closed before that test. On the development days, the agent and the optimizer were too close to separate.
2. **Predictions were too optimistic.** On the held out days, only 29 percent of the saving that the optimizer predicted came true.
3. **The result depends on where aircraft end the night.** When both aircraft had to end the night at the same airport, the optimizer's saving fell to 0.38 percent.
4. **This does not beat the airline.** The recorded day already includes the airline's own swaps, and every method is compared inside one simulator.
5. **The public data is incomplete.** It has no crew, passenger, seat, gate or maintenance information. All test days come from one airline, Delta, and one summer.

## How it works

```mermaid
flowchart LR
  A[Federal flight records<br/>FAA registry<br/>past airport forecasts] --> B[View at one hour<br/>later facts are hidden]
  B --> C[Simple rule]
  B --> D[Optimizer]
  B --> E[Gemini agent<br/>uses four tools]
  C --> F[Code checks each swap]
  D --> F
  E --> F
  F --> G[Approval<br/>a person in the app,<br/>code in the scored test]
  G --> H[Simulator counts<br/>the delay minutes]
```

1. **The view hides the future.** At each hour, a method sees only departures, arrivals and forecasts that already exist. A test checks this.
2. **Code decides what is legal.** A swap needs two aircraft of the same type at the same airport, with 30 minutes of notice.
3. **The simulator does the arithmetic.** The language model never calculates a delay. When a late aircraft delays the next flight, the simulator's median error is 7.2 minutes on storm days.
4. **Plans are saved and replayed.** Every score can be rebuilt without calling a model.
5. **The rules were fixed first.** The metrics and the 20 held out days were committed before the test, and the code refuses to run it twice.

## The weather outlook
A second, smaller model estimates the share of departures that will leave at least 15 minutes late in the next 24 hours at Atlanta, Minneapolis and Detroit. On a full test year it missed the hourly share by 10.07 points on average, against 10.69 for the usual rate. It is more useful for spotting bad hours: when it said 40 percent or more, 47.8 percent of flights left late, against a usual 27.6 percent.

## Status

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
1. [specs/spec.md](specs/spec.md) says what the project does and why.
2. [specs/evaluation.md](specs/evaluation.md) holds the metrics and test days that were fixed in advance.
3. [reports](reports) holds one report for each part, with what failed.
4. [src/disruption_replay](src/disruption_replay) holds the code, and [demo](demo) holds the public demo.

## Data sources
Flight records come from the Bureau of Transportation Statistics. Aircraft types come from the FAA registry. Observed weather and past airport forecasts come from the Iowa Environmental Mesonet. Forecasts for the weather outlook come from [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0). [specs/data.md](specs/data.md) lists the terms and limits of each source.
