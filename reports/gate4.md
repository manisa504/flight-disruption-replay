# Gate 4 report: held out test

Date: 2026-12-26. The numbers come from reports/gate4.json, reports/held_out_results.csv and reports/held_out_days_described.csv. The 20 held out days were scored once, after the plan was committed. The code now refuses a second run.

**The Gemini agent was not run on these days.** The budget for model calls was closed before this gate, and that change was written into the specification first. The agent has a result on the 10 development days only, in reports/gate3.md.

## Result on 20 held out storm days
| Method | Delay minutes | Saved | Share of all delay | Mean daily share (95 percent interval) | Swaps |
|---|---|---|---|---|---|
| No action | 1,452,526 | 0 | 0% | 0% | 0 |
| Simple rule | 1,422,160 | 30,366 | 2.09% | 2.42% (1.76 to 3.05) | 805 |
| OR Tools optimizer | 1,416,871 | 35,655 | 2.45% | 2.75% (2.05 to 3.42) | 848 |
| Perfect foresight (diagnostic) | 1,379,033 | 73,493 | 5.06% | 4.86% (4.08 to 5.65) | 751 |

1. Aircraft swaps reduce simulated delay by a small amount. The optimizer cut delay on all 20 days, and the simple rule on 19.
2. The saving is smaller than on the development days, where the optimizer saved 3.41 percent. The held out figure is the one to quote.
3. The optimizer beats the simple rule on 14 of 20 days. The mean daily difference is 0.32 percentage points (0.05 to 0.62).
4. Flights at least 15 minutes late fall from 16,400 to 16,182 with the optimizer, which is 218 flights or 1.3 percent.
5. Of the delay that came with a late aircraft, the optimizer removes 8.26 percent.

## Strict night airport test (diagnostic)
When both aircraft must be scheduled to end the night at the same airport, the saving falls to 0.38 percent for the optimizer and 0.27 percent for the simple rule. An airline's true value lies somewhere between this case and the main result, and depends on its maintenance plan.

## The three days where the optimizer did worst
| Day | Saved | Perfect foresight | Cancelled flights | Predicted saving, minutes | Real saving, minutes | Swaps not applied |
|---|---|---|---|---|---|---|
| June 14 | 0.39% | 5.09% | 5.4% | 11,937 | 518 | 17 of 71 |
| June 18 | 0.42% | 5.33% | 3.9% | 10,837 | 505 | 15 of 71 |
| September 19 | 0.60% | 2.10% | 0.8% | 1,716 | 366 | 2 of 27 |

1. June 14 and June 18 had room for a good plan, because perfect foresight saved more than 5 percent. The optimizer chose swaps that looked large and were not. Many flights were cancelled later in the day, and about one planned swap in five could not be applied.
2. September 19 had little room for any method. Only 17.6 percent of its delay came with a late aircraft, and perfect foresight saved 2.10 percent.
3. These explanations were found after the run. They fit the data but were not tested.

## Prediction is the weak point
Over the 20 days the optimizer's hourly predictions add up to 123,712 minutes saved. The real saving was 35,655 minutes, or 29 percent of that. Part of the gap comes from the 140 of 988 planned swaps that were not applied. The minutes shown next to a single swap are therefore too optimistic, and the demo must say so. Perfect foresight saves about twice as much as the optimizer with fewer swaps, so better prediction would help more than a better choice of swaps.

## Limits
1. The saving is simulated. Nobody can observe the same day with other aircraft.
2. The recorded day already includes the airline's own swaps, so this measures what could be added to them.
3. Swaps carry no cost for crews, gates or maintenance, and seat counts are unknown.
4. The simulator assigns 12 percent more delay to late aircraft than the airline reports on normal days, so the savings may be somewhat optimistic.
5. All days are from one airline and one summer.
6. Perfect foresight plans one hour at a time and is not a strict upper bound. On June 4 the optimizer did better.

## Effect on later gates
The public story must lead with a small, measured saving. It may say that the agent roughly matched the optimizer on 10 development days, and it must say that the agent had no held out test.
