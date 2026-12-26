# Evaluation plan: Disruption Replay

Freeze this file before Gate 1. Record later changes with a date and a reason.

## Metrics
Total delay minutes, flights over 15 minutes late, number of swaps, simulator error, invalid proposals, planning time, and cost per replayed day.

Total delay minutes is the sum of arrival delay, with early arrivals counted as zero. Reports show delay removed as a share of all delay and as a share of delay that came with a late aircraft. Reports also count swapped aircraft that end the day at a different airport.

## Baselines
No action, a simple swap rule, and an OR Tools optimizer.

## Test cases
10 development days and 20 held out days, chosen by a written rule before any result is seen. The rule is in src/disruption_replay/days.py and uses only observed weather and the schedule.

A storm day has at least one hub with thunderstorm reports in 2 or more local hours between 06:00 and 21:59, and at least 10 percent of that hub's scheduled Delta departures fall in those hours.

A normal day has no thunderstorm report, visibility of at least 3 miles and gusts under 25 knots at all three hubs in the same hours. Normal days measure simulator error.

A hash with a fixed seed orders the storm days. The first 10 are development days and the next 20 are held out days.

## Weather outlook
The outlook is scored on dates that were not used to build it. It must not train on a held out storm day.

## Shared limits
Every method follows the limits at the top of src/disruption_replay/planners.py: hourly decisions, 30 minutes of notice, 5 swaps an hour, 2 swaps a day for each aircraft, and a predicted saving of at least 30 minutes for each swap. Reports also show the saving for each swap.

The held out days were frozen on 2026-12-26 in reports/held_out_days.json. The code refuses to run them before Gate 4.

## Rules
1. Choose models and limits on validation data only.
2. Score the test split once.
3. Report confidence intervals for the main comparison.
4. List failures with examples.
5. Say clearly when a simpler method wins.
6. Every method gets the same forecasts and the same automatic approval of legal swaps.
7. Compare all methods inside the simulator. Use the recorded day only to measure simulator error.

## Change before Gate 4, 2026-12-26
Reason: the budget for model calls is closed. This was written before any held out day was run.
1. No action, the simple rule and the optimizer run on all 20 held out days. The agent does not run on them.
2. The main result is the optimizer's mean daily share of delay saved, with a bootstrap 95 percent interval over days.
3. The second result is the paired daily difference between the optimizer and the simple rule, with the same kind of interval.
4. Perfect foresight and the strict night airport test are diagnostics, as in Gate 2.
5. Planner settings come from reports/plan_params.json and do not change.

## Weather outlook plan, fixed 2026-12-26 before any score
1. Training days are January 2024 to September 2025. Test days are October 2025 to September 2026. This replaces the plan to use summer only, because a summer model would be untested in December.
2. The outlook estimates the share of flown departures at least 15 minutes late, for every reporting airline, at each hub and local hour. Cancelled flights are not in this share.
3. Forecasts are Open-Meteo day ahead forecasts. Traffic is the usual number of departures in training, because the live page has no live schedule.
4. The main score is the squared error over single flights. The report also shows the average miss of the hourly share in percentage points.
5. The outlook is compared with the average rate for that hub and hour, with a rule that adds one thunderstorm term to that rate, and with the same model without weather. The last comparison shows what the weather adds.
6. Intervals come from a bootstrap over days. The penalty is chosen inside the training months.
7. The test year is scored once. The model that was scored is the model that goes live.
8. The held out storm days fall in the test year, so the outlook never trains on them.
