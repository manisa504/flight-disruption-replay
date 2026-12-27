# Tasks: Disruption Replay

Each gate ends with a report and a stop. Manisha answers GO or explains what to fix.

## Gate 0: Data audit
1. [x] T001 Load the flight months into DuckDB on a local computer.
2. [x] T002 Report missing tail numbers, above all on cancelled flights.
3. [x] T003 Rebuild each aircraft's daily chain of flights and report broken chains.
4. [x] T004 Choose one carrier and up to three hub airports.
5. [x] T005 Write the rule that selects storm days.

Pass when: The share of usable aircraft chains is known and accepted.

## Gate 1: Simulator
1. [x] T101 Build the delay model with minimum turnaround by aircraft type.
2. [x] T102 Compare simulated delays with recorded delays on normal days.
3. [x] T103 Add the hour by hour view and the leakage test.
4. [x] T104 Publish the simulator error.

Pass when: The simulator error is published and the leakage test passes.

## Gate 2: Baselines
1. [x] T201 Build the simple swap rule.
2. [x] T202 Build the OR Tools optimizer with the same limits.
3. [x] T203 Run no action and both baselines on the development days.
4. [x] T204 Freeze the list of 20 held out days.

Pass when: All baselines run from one command with the same limits.

## Gate 3: Recovery agent
1. [x] T301 Expose tools for the current state, legal swaps and plan testing.
2. [x] T302 Build the agent on the Gemini API with a limit on steps and a limit on spending.
3. [x] T303 Reject invalid proposals in code and log them.
4. [x] T304 Add the approval step.

Pass when: No invalid swap can enter the replay in the test suite.

## Gate 4: Held out test
1. [x] T401 Run no action, the simple rule and the optimizer once on the 20 days. The agent does not run, because the model budget is closed.
2. [x] T402 Report results for each day and overall, with confidence intervals.
3. [x] T403 Explain the three days where the optimizer did worst.
4. [x] T404 Keep the result even if the optimizer loses.

Pass when: The results table is committed with no changes after the run.

## Gate 5: Live weather outlook
1. [x] T501 Build a small model that estimates the share of departures more than 15 minutes late from the forecast, hub, hour and scheduled traffic.
2. [x] T502 Train and test it on separate dates with day ahead forecasts, not observed weather.
3. [x] T503 Connect the Open-Meteo API with caching, a timeout and a clear failure state.
4. [x] T504 Compare the outlook with the average rate and with the thunderstorm rule.

Pass when: The accuracy comparison is committed and the failure test passes.

## Gate 6: Google Cloud deployment
1. [x] T601 Write Terraform with a separate service account for each service, and load BigQuery with partitions and a query cost cap.
2. [ ] T602 Add Identity Aware Proxy, logging and a budget alert. Not finished: visitors without a login are blocked, but the owner's signed in visit failed. Manisha chose to skip it.
3. [x] T603 Run live checks and save the evidence.
4. [x] T604 Provide one teardown command and run it after capture.

Pass when: Live checks pass, evidence is saved, and teardown is confirmed.

## Gate 7: Public demo on Vercel
1. [x] T701 Replace the starter in demo with a finished sandbox app that matches specs/demo.md.
2. [x] T702 Use stored results only. The demo makes no cloud or model calls and holds no secrets.
3. [x] T703 Test it at phone width and by keyboard.
4. [x] T704 Ask Manisha before running the production deploy.
5. [x] T705 Record the live URL in README.md.

Pass when: The Vercel URL opens in a private window with no login and no console errors.

## Gate 8: GitHub Pages story
1. [x] T801 Replace the starter in site with the project story from specs/showcase.md.
2. [x] T802 Lead with the user's problem, then the main result, then the three diagrams.
3. [x] T803 Link to the Vercel demo and the repository. Both links are on the page.
4. [ ] T804 Publish through .github/workflows/pages.yml.

Pass when: The Pages URL opens in a private window and every link works.

## Gate 9: Film
1. [x] T901 Animate the problem in the first minute and the solution in the second minute with Blender.
2. [x] T902 Keep the first version generic, with no measured result. A visible line says that the comparison shot is an illustration.
3. [x] T903 Update video/script.json to match the approved storyboard, then run video/narrate.py for the voice and captions.
4. [x] T904 Check that the Blender half runs 115 to 125 seconds and view ten frames.
5. [x] T905 Embed the MP4 on the Pages site.
6. [x] T906 Add a second half about what was built. It shows the real demo, real flights and measured results with their limits. Manisha asked for it on 2026-12-27. Every AI illustration has a visible label.
7. [x] T907 Join both halves into one film of about four minutes that starts with music. Manisha asked for it on 2026-12-27.

Pass when: The first half contains no number that looks like a result, the second half contains only measured numbers, and captions are readable.
