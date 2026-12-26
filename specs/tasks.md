# Tasks: Disruption Replay

Each gate ends with a report and a stop. Manisha answers GO or explains what to fix.

## Gate 0: Data audit
1. [ ] T001 Load three months into BigQuery with partitions and a query cost cap.
2. [ ] T002 Report missing tail numbers, above all on cancelled flights.
3. [ ] T003 Rebuild each aircraft's daily chain of flights and report broken chains.
4. [ ] T004 Choose one carrier and up to three hub airports.
5. [ ] T005 Write the rule that selects storm days.

Pass when: The share of usable aircraft chains is known and accepted.

## Gate 1: Simulator
1. [ ] T101 Build the delay model with minimum turnaround by aircraft type.
2. [ ] T102 Compare simulated delays with recorded delays on normal days.
3. [ ] T103 Add the hour by hour view and the leakage test.
4. [ ] T104 Publish the simulator error.

Pass when: The simulator error is published and the leakage test passes.

## Gate 2: Baselines
1. [ ] T201 Build the simple swap rule.
2. [ ] T202 Build the OR Tools optimizer with the same limits.
3. [ ] T203 Run no action and both baselines on the development days.
4. [ ] T204 Freeze the list of 20 held out days.

Pass when: All baselines run from one command with the same limits.

## Gate 3: Recovery agent
1. [ ] T301 Expose tools for the current state, legal swaps and plan testing.
2. [ ] T302 Build the agent on Vertex AI with a limit on steps.
3. [ ] T303 Reject invalid proposals in code and log them.
4. [ ] T304 Add the approval step.

Pass when: No invalid swap can enter the replay in the test suite.

## Gate 4: Held out test
1. [ ] T401 Run all four methods once on the 20 days.
2. [ ] T402 Report results for each day and overall, with confidence intervals.
3. [ ] T403 Explain the three days where the agent did worst.
4. [ ] T404 Keep the result even if the agent loses.

Pass when: The four way table is committed with no changes after the run.

## Gate 5: Google Cloud deployment
1. [ ] T501 Write Terraform with a separate service account for each service.
2. [ ] T502 Add Identity Aware Proxy, logging and a budget alert.
3. [ ] T503 Run live checks and save the evidence.
4. [ ] T504 Provide one teardown command and run it after capture.

Pass when: Live checks pass, evidence is saved, and teardown is confirmed.

## Gate 6: Public demo on Vercel
1. [ ] T601 Replace the starter in demo with a finished sandbox app that matches specs/demo.md.
2. [ ] T602 Use stored results only. The demo makes no cloud or model calls and holds no secrets.
3. [ ] T603 Test it at phone width and by keyboard.
4. [ ] T604 Ask Manisha before running the production deploy.
5. [ ] T605 Record the live URL in README.md.

Pass when: The Vercel URL opens in a private window with no login and no console errors.

## Gate 7: GitHub Pages story
1. [ ] T701 Replace the starter in site with the project story from specs/showcase.md.
2. [ ] T702 Lead with the user's problem, then the main result, then the three diagrams.
3. [ ] T703 Link to the Vercel demo and the repository.
4. [ ] T704 Publish through .github/workflows/pages.yml.

Pass when: The Pages URL opens in a private window and every link works.

## Gate 8: One minute video
1. [ ] T801 Copy measured results into reports/facts.json with a source file for each.
2. [ ] T802 Run the installed brag skill with video/BRAG_BRIEF.md.
3. [ ] T803 Run video/narrate.py to make the ElevenLabs voice and captions.
4. [ ] T804 Check that the video runs 55 to 62 seconds and view five frames.
5. [ ] T805 Embed the MP4 on the Pages site.

Pass when: Every number in the video matches reports/facts.json, and captions are readable.

