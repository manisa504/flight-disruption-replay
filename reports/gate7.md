# Gate 7 report: public demo

Date: 2026-12-26. The checks are in reports/gate7.json. **The demo is live at https://disruption-replay.vercel.app. The gate condition is met:** the address opens in a fresh browser without a login and without a console error.

## What the visitor does
The first view is a map and timeline of Delta's day on July 10, 2026. The visitor moves the clock and switches three of the agent's swaps on or off. The delay so far updates next to the result with no action. A second view shows the full test results, and a third shows a weather outlook that was saved on December 26, 2026.

## How the example was chosen
1. The day is the development day where the agent's saving was closest to its average over ten days.
2. The three swaps are the ones with the largest predicted saving on six different aircraft.
3. Neither rule uses the real outcome of a swap.

## Result shown
| | Delay minutes |
|---|---|
| No action | 98,037 |
| The three swaps | 97,655 |
| All 63 swaps by the agent | 94,781 |

One of the three swaps was predicted to save 336 minutes and saved nothing. Flight 3093 left 170 minutes earlier and flight 3071 left 170 minutes later. The page says so.

## Checks
All 24 browser checks passed on the public address at 1280 and 360 pixels wide. The clock and the switches were used by keyboard only. The totals equal the reports. The page made no network call after it loaded, and the console showed no error.

## What went wrong on the way
1. The first version gave a wrong reason for the swap that saved nothing. A check against the simulator corrected it.
2. The first timeline drew late flights on top of each other and showed cancelled flights as waiting. Both are fixed.

## Publishing
Manisha approved the publication. The demo runs on the free Vercel plan of her account. The site files of the project, such as the check script and settings, are not reachable from the address.

## Limits
1. The map does not draw flights to or from San Juan and St. Thomas. Their delay is in the totals.
2. The stored file contains the whole day, although the page hides later facts until the clock reaches them.
3. The page was not tested with a screen reader or in Safari or Firefox.
