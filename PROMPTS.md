# Claude Code prompts

## Start

```text
You are building "Disruption Replay", a public portfolio project by Manisha Shah.

Replays a real storm day and measures whether an agent's aircraft swaps would have reduced delays.

Read CLAUDE.md first, then every file in specs, then architecture/replay.drawio. These files are the source of truth.

Before writing any code:
1. Tell me in ten lines or fewer what you will build, which services on Google Cloud you will use, and what could make this project fail.
2. List any requirement that is unclear, that conflicts with another one, or that cannot be tested. Propose the fix. Wait for my answer.
3. After I approve, update specs/spec.md and mark it approved with today's date.

Then start Gate 0: Data audit.
1. Load the flight months into DuckDB on a local computer.
2. Report missing tail numbers, above all on cancelled flights.
3. Rebuild each aircraft's daily chain of flights and report broken chains.
4. Choose one carrier and up to three hub airports.
5. Write the rule that selects storm days.

Known risk: BTS shows the aircraft that flew. It does not show the airline's original plan or its reasons. It also has no crew or passenger data. The project can compare delay minutes with the recorded day. It cannot claim to beat the airline's controllers.

Gate 0 passes when: The share of usable aircraft chains is known and accepted.

Write reports/gate0.md and reports/gate0.json, commit locally, show me the results, and stop. Do not start Gate 1 until I say GO. Do not create a cloud resource, push, or deploy in this gate.
```

## Gate 1: Simulator

```text
GO for Gate 1: Simulator.

Read CLAUDE.md, specs/spec.md and the Gate 1 section of specs/tasks.md again. Then complete these tasks in order:
1. Build the delay model with minimum turnaround by aircraft type.
2. Compare simulated delays with recorded delays on normal days.
3. Add the hour by hour view and the leakage test.
4. Publish the simulator error.

Write the tests first. This gate passes when: The simulator error is published and the leakage test passes.

Write reports/gate1.md and reports/gate1.json. Include what failed. Show me the results and stop.
```

## Gate 2: Baselines

```text
GO for Gate 2: Baselines.

Read CLAUDE.md, specs/spec.md and the Gate 2 section of specs/tasks.md again. Then complete these tasks in order:
1. Build the simple swap rule.
2. Build the OR Tools optimizer with the same limits.
3. Run no action and both baselines on the development days.
4. Freeze the list of 20 held out days.

Write the tests first. This gate passes when: All baselines run from one command with the same limits.

Write reports/gate2.md and reports/gate2.json. Include what failed. Show me the results and stop.
```

## Gate 3: Recovery agent

```text
GO for Gate 3: Recovery agent.

Read CLAUDE.md, specs/spec.md and the Gate 3 section of specs/tasks.md again. Then complete these tasks in order:
1. Expose tools for the current state, legal swaps and plan testing.
2. Build the agent on the Gemini API with a limit on steps and a limit on spending.
3. Reject invalid proposals in code and log them.
4. Add the approval step.

Write the tests first. This gate passes when: No invalid swap can enter the replay in the test suite.

Write reports/gate3.md and reports/gate3.json. Include what failed. Show me the results and stop.
```

## Gate 4: Held out test

```text
GO for Gate 4: Held out test.

Read CLAUDE.md, specs/spec.md and the Gate 4 section of specs/tasks.md again. Then complete these tasks in order:
1. Run all four methods once on the 20 days.
2. Report results for each day and overall, with confidence intervals.
3. Explain the three days where the agent did worst.
4. Keep the result even if the agent loses.

Write the tests first. This gate passes when: The four way table is committed with no changes after the run.

Write reports/gate4.md and reports/gate4.json. Include what failed. Show me the results and stop.
```

## Gate 5: Live weather outlook

```text
GO for Gate 5: Live weather outlook.

Read CLAUDE.md, specs/spec.md and the Gate 5 section of specs/tasks.md again. Then complete these tasks in order:
1. Build a small model that estimates the share of departures more than 15 minutes late from the forecast, hub, hour and scheduled traffic.
2. Train and test it on separate dates with day ahead forecasts, not observed weather.
3. Connect the Open-Meteo API with caching, a timeout and a clear failure state.
4. Compare the outlook with the average rate and with the thunderstorm rule.

Write the tests first. This gate passes when: The accuracy comparison is committed and the failure test passes.

Write reports/gate5.md and reports/gate5.json. Include what failed. Show me the results and stop.
```

## Gate 6: Google Cloud deployment

```text
GO for Gate 6: Google Cloud deployment.

Read CLAUDE.md, specs/spec.md and the Gate 6 section of specs/tasks.md again. Then complete these tasks in order:
1. Write Terraform with a separate service account for each service, and load BigQuery with partitions and a query cost cap.
2. Add Identity Aware Proxy, logging and a budget alert.
3. Run live checks and save the evidence.
4. Provide one teardown command and run it after capture.

Write the tests first. This gate passes when: Live checks pass, evidence is saved, and teardown is confirmed.

Write reports/gate6.md and reports/gate6.json. Include what failed. Show me the results and stop.
```

## Gate 7: Public demo on Vercel

```text
GO for Gate 7: Public demo on Vercel.

Read CLAUDE.md, specs/spec.md and the Gate 7 section of specs/tasks.md again. Then complete these tasks in order:
1. Replace the starter in demo with a finished sandbox app that matches specs/demo.md.
2. Use stored results only. The demo makes no cloud or model calls and holds no secrets.
3. Test it at phone width and by keyboard.
4. Ask Manisha before running the production deploy.
5. Record the live URL in README.md.

Write the tests first. This gate passes when: The Vercel URL opens in a private window with no login and no console errors.

Write reports/gate7.md and reports/gate7.json. Include what failed. Show me the results and stop.
```

## Gate 8: GitHub Pages story

```text
GO for Gate 8: GitHub Pages story.

Read CLAUDE.md, specs/spec.md and the Gate 8 section of specs/tasks.md again. Then complete these tasks in order:
1. Replace the starter in site with the project story from specs/showcase.md.
2. Lead with the user's problem, then the main result, then the three diagrams.
3. Link to the Vercel demo and the repository.
4. Publish through .github/workflows/pages.yml.

Write the tests first. This gate passes when: The Pages URL opens in a private window and every link works.

Write reports/gate8.md and reports/gate8.json. Include what failed. Show me the results and stop.
```

## Gate 9: Two minute film

```text
GO for Gate 9: Two minute film.

Read CLAUDE.md, specs/spec.md and the Gate 9 section of specs/tasks.md again. Then complete these tasks in order:
1. Animate the problem in the first minute and the solution in the second minute with Blender.
2. Keep the first version generic, with no measured result. A visible line says that the comparison shot is an illustration.
3. Update video/script.json to match the approved storyboard, then run video/narrate.py for the voice and captions.
4. Check that the film runs 115 to 125 seconds and view ten frames.
5. Embed the MP4 on the Pages site.

Write the tests first. This gate passes when: The film contains no unmeasured number, and captions are readable.

Write reports/gate9.md and reports/gate9.json. Include what failed. Show me the results and stop.
```
