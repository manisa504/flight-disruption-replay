# Side study: the storm of December 20, 2026 at Portland and Seattle

Date: 2026-12-26. Every number comes from reports/winter_prediction.json, and "python -m disruption_replay.winter" rebuilds it. This study is separate from the scored swap test and does not change it.

BTS has not published December 2026 flights yet. This report is therefore a prediction, and nobody has checked it against the recorded day.

## Method
1. The study takes every reporting airline at Portland (PDX) and Seattle (SEA) over five winters, November to February, 2021 to 2026. That gives 1,202 airport days with weather and flights.
2. Observed weather sorts each day. A snow day has snow in at least 3 hours between 05:00 and 22:59. A heavy rain day has at least 1 inch of rain and is not a snow day. All other days are ordinary. These limits were set before any delay was read.
3. The prediction for a storm is the middle value of past days of the same type at the same airport. The range runs from the 10th to the 90th percentile.
4. Carried delay follows each aircraft after it leaves late, and stops when the aircraft is back on schedule. It uses one 40 minute turnaround for every type.

## Prediction for December 20, 2026

### Portland: heavy rain day
Observed weather: 1.53 inches of rain or melted snow, 2 hours with snow, 0 hours with visibility under 1 mile. The prediction uses 19 similar days.

| Measure | Ordinary day | Predicted | Range |
|---|---|---|---|
| Departures at least 15 minutes late, percent | 12.5 | 16.4 | 10.9 to 41.6 |
| Cancelled departures, percent | 0.6 | 0.6 | 0.0 to 15.0 |
| Departure delay for each flight, minutes | 8.5 | 12.0 | 5.5 to 37.8 |
| Delay carried to other airports by late aircraft, minutes | 431.0 | 714.0 | 214.0 to 2,697.0 |
| Other airports that received that delay | 9.0 | 13 | 6 to 23 |

### Seattle: snow day
Observed weather: 1.62 inches of rain or melted snow, 9 hours with snow, 8 hours with visibility under 1 mile. The prediction uses 29 similar days.

| Measure | Ordinary day | Predicted | Range |
|---|---|---|---|
| Departures at least 15 minutes late, percent | 16.3 | 34.5 | 18.6 to 69.0 |
| Cancelled departures, percent | 0.5 | 6.4 | 0.2 to 29.8 |
| Departure delay for each flight, minutes | 10.1 | 24.8 | 10.5 to 79.5 |
| Delay carried to other airports by late aircraft, minutes | 1,115.0 | 2,819.0 | 1,208.0 to 9,396.0 |
| Other airports that received that delay | 21.0 | 42 | 23 to 70 |

## Test on past winters
Each past storm day was predicted from the other winters only. The table compares the average error with the error of guessing a typical winter day. An honest 10th to 90th percentile range should hold about 80 percent of days.

| Storm type | Days | Measure | Error | Error of a typical day guess | Days inside the range |
|---|---|---|---|---|---|
| PDX snow | 14 | Departures at least 15 minutes late, percent | 16.5 | 37.0 | 71% |
| PDX snow | 14 | Cancelled departures, percent | 13.5 | 18.1 | 71% |
| PDX snow | 14 | Departure delay for each flight, minutes | 32.0 | 46.3 | 71% |
| PDX snow | 14 | Delay carried to other airports by late aircraft, minutes | 1,415.1 | 2,259.6 | 71% |
| PDX snow | 14 | Other airports that received that delay | 10.6 | 17.2 | 79% |
| PDX heavy rain | 19 | Departures at least 15 minutes late, percent | 11.0 | 10.2 | 68% |
| PDX heavy rain | 19 | Cancelled departures, percent | 4.3 | 4.1 | 89% |
| PDX heavy rain | 19 | Departure delay for each flight, minutes | 10.5 | 10.5 | 68% |
| PDX heavy rain | 19 | Delay carried to other airports by late aircraft, minutes | 816.6 | 744.7 | 58% |
| PDX heavy rain | 19 | Other airports that received that delay | 6.4 | 6.1 | 74% |
| SEA snow | 29 | Departures at least 15 minutes late, percent | 18.6 | 23.7 | 66% |
| SEA snow | 29 | Cancelled departures, percent | 9.7 | 10.3 | 76% |
| SEA snow | 29 | Departure delay for each flight, minutes | 21.0 | 24.4 | 69% |
| SEA snow | 29 | Delay carried to other airports by late aircraft, minutes | 3,707.6 | 4,244.2 | 66% |
| SEA snow | 29 | Other airports that received that delay | 17.3 | 23.6 | 69% |
| SEA heavy rain | 16 | Departures at least 15 minutes late, percent | 13.7 | 11.8 | 56% |
| SEA heavy rain | 16 | Cancelled departures, percent | 4.9 | 4.4 | 56% |
| SEA heavy rain | 16 | Departure delay for each flight, minutes | 11.6 | 9.7 | 56% |
| SEA heavy rain | 16 | Delay carried to other airports by late aircraft, minutes | 1,793.7 | 1,627.0 | 62% |
| SEA heavy rain | 16 | Other airports that received that delay | 12.6 | 11.2 | 62% |

## What the test shows
1. Snow days are predictable to a degree. At both airports the snow comparison beats the typical day guess on all five measures.
2. Heavy rain days are not. The rain comparison is no better than the typical day guess on any measure at either airport. The Portland prediction therefore adds no proven information beyond "a winter day, perhaps somewhat worse".
3. The ranges are too narrow. Most hold fewer than 80 percent of days, so a real storm falls outside them more often than the label suggests.
4. The errors are large even for snow. One Seattle snow day in this method can be off by about 19 percentage points of late departures.

## Limits
1. Each type has between 14 and 29 past days.
2. The method uses the weather that was observed, not a forecast. It estimates the effect of known weather and does not warn in advance.
3. Rain totals do not show wind, runway changes, icing or air traffic limits.
4. BTS covers the reporting airlines only, and carried delay ignores crews and passengers.

## Next check
Run "python -m disruption_replay.winter --score" when BTS publishes December 2026, which is likely in February or March 2027. The prediction file must not change before then.
