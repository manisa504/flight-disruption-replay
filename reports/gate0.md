# Gate 0 report: data audit

Date: 2026-12-26. Every number comes from reports/gate0.json, and "python -m disruption_replay.audit" rebuilds it.

## Result
The flight data can support the project. For Delta, 98.25 percent of daily aircraft chains are usable. That is 93,151 of 94,806 chains and 350,432 of 356,389 flown flights. A chain is usable when no link is broken, no flight diverted, every time is present and the aircraft type is known.

The share, the carrier, the hubs and the day rule were accepted on 2026-12-26 with the GO for Gate 1.

## Data loaded
| Month in 2026 | Source rows | Loaded rows |
|---|---|---|
| June | 607,577 | 607,577 |
| July | 631,970 | 631,970 |
| August | 608,389 | 608,389 |
| September | 570,266 | 570,266 |

## Missing tail numbers
No flown flight lacks a tail number. Among cancelled flights, 4,836 of 42,726 (11.32 percent) lack one. Delta has 12 flights without a tail number, and all of them were cancelled. The FAA registry matched 5,930 of 5,931 tail numbers.

## Carrier comparison
| Carrier | Flights | Usable chains | Airport breaks | Diverted | Largest hub |
|---|---|---|---|---|---|
| WN | 472,899 | 95.46% | 2.24% | 2.29% | DEN 31,154 |
| DL | 361,043 | 98.25% | 0.11% | 1.64% | ATL 83,317 |
| AA | 340,686 | 96.93% | 1.24% | 1.83% | DFW 56,631 |
| UA | 292,841 | 96.82% | 1.49% | 1.69% | ORD 38,856 |
| AS | 122,263 | 98.64% | 0.54% | 0.82% | SEA 28,971 |

The JSON file holds all 12 carriers.

**Recommendation: Delta with ATL, MSP and DTW.** Delta has the highest usable share of the four largest carriers. ATL is the largest single carrier hub in the data, so a storm there touches many aircraft and gives many possible swaps. Alaska has a slightly higher share, but its largest hub has about a third of the departures.

## Day rule
The rule uses only observed weather and the schedule. Its thresholds were written before any day was counted, and no delay was compared across days.

1. A storm day has at least one hub with thunderstorm reports in 2 or more local hours between 06:00 and 21:59. At least 10 percent of that hub's scheduled Delta departures must fall in those hours. Reports of a thunderstorm near the airport count.
2. A normal day has no thunderstorm report, visibility of at least 3 miles and gusts under 25 knots at all three hubs in the same hours.

The rule gives 34 storm days, 33 normal days and 55 other days. A hash with a fixed seed proposes 10 development days and 20 held out days. Gate 2 freezes the held out list. Details for each hub and day are in reports/days.csv.

## Weather coverage
Observed weather covers every hour at ATL and MSP, and all but one of 2,928 hours at DTW. The longest gap between airport forecasts is 6.6 hours, close to the normal six hour cycle. Day ahead forecasts from Open-Meteo cover every hour.

## Checks
1. All 26 tests pass.
2. A second audit run produced an identical gate0.json.
3. The computed arrival time matches the scheduled local clock for 99.998 percent of flights.
4. Five aircraft days, picked by hash, match the raw BTS rows flight by flight. They are in gate0.json under "traces".

## What failed or changed
1. The three summer months gave only 29 storm days. The rule stayed the same, and September was added as the plan required.
2. The airport time zone list lacked PBI. This made Delta look worse at first (96.87 percent clean chains). PBI is now added in code.
3. Allegiant leaves the N out of its tail numbers. The ingest code now adds it.
4. The Iowa weather service timed out twice before it worked. The download code retries.
5. My first airport coordinates for Open-Meteo were up to about 3 km off. I corrected them and downloaded the forecasts again.

## Limits
1. ATL qualifies on 23 of the 34 storm days, MSP on 9 and DTW on 6. The final result will mostly describe Atlanta storms.
2. Usable chains fall from 98.80 percent on normal days to 97.13 percent on storm days, partly because more flights divert. Gate 1 must state how the simulator treats those aircraft.
3. BTS omits international flights and flights without passengers. Some idle gaps are therefore not real, and a swap could look possible when the aircraft was busy. This matters most for wide body aircraft. Gate 1 should decide whether to limit swaps to narrow body aircraft.
4. The aircraft type does not show seat count or cabin layout.
5. The recorded tail numbers already include the airline's own swaps.
