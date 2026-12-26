# Gate 1 report: simulator

Date: 2026-12-26. Every number comes from reports/gate1.json, and "python -m disruption_replay.validate" rebuilds it.

## Result
The simulator error is published below and the leakage test passes, so the gate condition is met.

1. When an aircraft arrives too late for its next flight, the simulator predicts that departure with a median error of 6.8 minutes on 33 normal days. The mean error is 15.3 minutes.
2. On 10 development storm days, the median error is 7.2 minutes and the mean error is 20.4 minutes.
3. **Aircraft swaps can reach only part of the delay.** On the development storm days, 32.5 percent of delay minutes came with a late aircraft. The rest belonged to the flight itself, for example weather, traffic or crew. A swap cannot remove that rest.

## How the simulator works
A flight leaves at the later of its schedule and the time its aircraft is ready, plus a delay of its own. The aircraft is ready after its last arrival plus a minimum turnaround for its type. A swap changes the aircraft. The flight keeps its own delay and its recorded block time.

A flight that leaves earlier because of a swap may still meet the hold at that airport. The simulator applies the median extra delay of flights at the same airport and hour when that is larger.

The minimum turnaround is the shortest tenth of turnarounds under time pressure. It ranges from 39 minutes for a Boeing 717 to 64 minutes for a Boeing 757-300. It was fitted on 59 days that are neither normal, development nor held out days.

## Error when an aircraft arrives late
| Method | Normal days, median | Normal days, mean | Storm days, median | Storm days, mean |
|---|---|---|---|---|
| Simulator | 6.8 min | 15.3 min | 7.2 min | 20.4 min |
| Copy the previous delay | 11.0 min | 28.0 min | 13.0 min | 33.1 min |
| Assume on time | 37.0 min | 60.3 min | 53.0 min | 76.7 min |

The test has 8,740 flights on normal days and 4,950 on storm days. The simulator predicts departures too early on average, by 8.3 minutes on normal days and 14.0 minutes on storm days.

## Error when looking ahead from one hour
At 18:00 UTC, the simulator projects every flight that has not left, using only what was visible.

| Measure | Normal days | Storm days |
|---|---|---|
| Median arrival error | 10.0 min | 18.0 min |
| Mean arrival error | 22.5 min | 42.7 min |
| Mean error if every flight were on time | 27.3 min | 45.7 min |
| Delay minutes predicted | 237,192 | 97,234 |
| Delay minutes recorded | 872,266 | 605,574 |

**This is the main weakness.** The projection knows only delays that already exist. It predicts 27 percent of the delay still to come on normal days and 16 percent on storm days. It can rank aircraft that are already late. It cannot forecast the day's total.

This weakness limits what the optimizer and the agent know when they plan. It does not enter the final score, which uses the recorded delay of each flight.

## Check against the airline's own labels
Airlines report how many minutes of each late arrival came from a late aircraft. On normal days, the simulator assigns 315,416 minutes and the airline reports 280,505. The correlation across 15,245 flights is 0.73.

## Leakage test
On all 43 days and at five hours each, the test adds 45 minutes to every later event and cancels some later flights. The visible state stays identical every time. Separate tests cover forecasts and cancellations.

The view gives two facts for the whole day, because BTS has no better source:
1. It shows the aircraft that flew each flight. The original assignment is not public.
2. It leaves out aircraft whose record is not usable. They are 0.8 percent of flights on normal days and 1.1 percent on storm days.

## Swap limits in code
The code rejects a swap between different types, at different airports, after departure, with a wide body aircraft, or with an aircraft that was scheduled to sit for 4 hours or more. Long gaps on the fitting days peak between 8 and 12 hours, which fits international round trips that BTS omits.

## What failed or stayed weak
1. Rebuilding the recorded day gives zero error. That holds by construction and is not evidence of accuracy, so it is not part of the result.
2. "Normal" describes the weather at the three hubs only. July 6 was normal by that rule and still had 81,385 delay minutes.
3. The effect of a swap cannot be checked against reality, because nobody recorded the day with the other aircraft. The tests above check the parts of the model, not that final step.
4. The simulator ends each day at the last flight. A swap can change which individual aircraft sleeps at an airport. Gate 2 explains why the number of aircraft of each type stays the same.
5. One of my tests was wrong at first and was corrected. All 43 tests now pass.

## Effect on Gate 2
1. A result near 32 percent would be the ceiling, and a real plan will fall well below it. Reports should show delay removed as a share of all delay and as a share of delay that came with an aircraft.
2. Gate 2 should count swapped aircraft that end the day at a different airport.
