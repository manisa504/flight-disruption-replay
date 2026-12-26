# Gate 2 report: baselines

Date: 2026-12-26. Every number comes from reports/gate2.json, and "python -m disruption_replay.compare" runs every method with the same limits. The gate condition is met.

These are development days. They are not the final result. The 20 held out days are frozen in reports/held_out_days.json, and the code refuses to run them before Gate 4.

## Result on 10 development storm days
| Method | Delay minutes | Saved | Share of all delay | Share of delay that came with an aircraft | Swaps |
|---|---|---|---|---|---|
| No action | 733,785 | 0 | 0% | 0% | 0 |
| Simple rule | 712,885 | 20,900 | 2.85% | 8.76% | 493 |
| OR Tools optimizer | 708,754 | 25,031 | 3.41% | 10.49% | 538 |
| Perfect foresight (diagnostic) | 691,566 | 42,219 | 5.75% | 17.69% | 475 |

1. Swaps help by a small amount. Both methods cut simulated delay on all 10 days.
2. The optimizer beats the simple rule on 9 of 10 days. The rule wins on July 17.
3. The mean daily saving is 3.35 percent for the rule (95 percent interval 2.27 to 4.38) and 3.91 percent for the optimizer (2.80 to 4.95). The intervals overlap, and 10 days is a small sample.
4. Flights at least 15 minutes late fall from 8,796 to 8,651 with the rule and 8,649 with the optimizer.
5. The simple rule needs 0.24 seconds of planning for each day, and the optimizer needs 0.27.

Perfect foresight uses the optimizer's method and limits but sees the hidden future. It shows the room that better prediction could open under these limits. It still plans one hour at a time, so it is not a strict upper bound.

## Limits shared by every method
The limits are in src/disruption_replay/planners.py and were written before any result was seen.
1. Decisions happen each hour from 12:00 to 02:00 UTC, for flights at ATL, MSP and DTW due in the next six hours.
2. A swapped flight leaves at least 30 minutes after the decision.
3. Each hour allows 5 swaps, and each aircraft may swap twice in a day.
4. The projection must show at least 30 minutes saved for each swap.
5. Code approves every legal swap. The app will require a person.

Every method receives the same view, projection and airport forecasts. The forecasts changed little: the typical extra delay of a hub flight under a thunderstorm forecast is within about 1 minute of the usual value.

## How the methods work
The simple rule takes the hub departure with the latest aircraft. It gives that flight the ready aircraft of the same type whose own flight leaves last. The optimizer scores every legal pair and picks the set with the largest predicted saving.

## Which aircraft ends the night where
A swap exchanges whole remaining routes between aircraft of one type. Each airport ends the night with the same number of aircraft of each type, and a test checks this. The individual aircraft differ: with the optimizer, 819 aircraft nights over 10 days end at another airport than recorded. That matters when a specific aircraft is due for maintenance, and BTS does not show maintenance plans.

As a strict side test, both aircraft had to be scheduled to end the night at the same airport. The saving falls to 0.41 percent for the rule and 0.45 percent for the optimizer. The true value for an airline lies somewhere between these cases and depends on its maintenance plan.

## What failed or changed
1. The first run let an overdue flight leave before its swap was decided. The first figures (3.31 and 4.04 percent) were too high and are void. The fix added the 30 minute rule to the simulator, and a test covers it. Gate 1 results did not change.
2. The optimizer first broke ties at random between runs. It now breaks them in a fixed order, and three runs with different seeds gave identical files.
3. The code rejected 32 swaps from the rule and 34 from the optimizer, because a later cancellation meant that the aircraft was not at the airport. The planners could not know this.
4. All 58 tests pass.

## Limits
1. The saving is simulated. Nobody can observe the same day with other aircraft.
2. The simulator assigns 12 percent more delay to late aircraft than the airline reports on normal days, so the savings may be somewhat optimistic.
3. The optimizer makes about 54 swaps a day. The model charges nothing for crew changes, gate changes or extra work.
4. Seat counts are unknown, so a swap inside one type could still leave passengers without a seat.

## Effect on Gate 3
The agent has little room. To beat the optimizer it must use information better, because the pairing step is already solved well. A more useful role may be to choose fewer swaps with the same saving and to explain each one. Gate 4 will report the saving for each swap as well as the total.
