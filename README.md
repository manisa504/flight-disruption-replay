# Disruption Replay

This project replays real storm days from federal flight records and measures how much delay aircraft swaps would have removed.

This is a research demo by Manisha Shah and not an operational aviation tool.

Try the demo: https://disruption-replay.vercel.app

## The question
I found nine public airline recovery agents. Several say they run on synthetic data, and the most complete one says it has measured no airline outcome. This project asks one question on real days: would the agent's plan have cut the delay minutes that were recorded?

## The answer so far
Swaps help, but only a little. The agent was not better than a standard optimizer.

| Method | 20 held out storm days, scored once | 10 development days |
|---|---|---|
| Simple rule | 2.09 percent less delay | 2.85 percent |
| Optimizer | 2.45 percent | 3.41 percent |
| Gemini agent | not tested | 3.33 percent |
| Perfect foresight, not possible in real life | 5.06 percent | 5.75 percent |

1. The agent has no held out result, because the model budget was closed before that test.
2. On the held out days, only 29 percent of the saving that the optimizer predicted came true.
3. All methods are compared inside one simulator. The recorded day already includes the airline's own swaps, so these results do not show that anyone could beat its controllers.
4. The public data has no crew, passenger, seat, gate or maintenance information.

## Where to look
1. specs/spec.md says what the project does and why.
2. reports holds one report for each gate, with the failures.
3. demo holds the code of the public demo.
4. infra holds the Google Cloud setup. It ran once, was checked and was then deleted. See reports/gate6.md.

## Run it
Run "cd demo", "npm install" and "npm run dev" for the demo. Run "pytest" for the tests. Tests that need the federal data are skipped until you download it with the code in src/disruption_replay.
