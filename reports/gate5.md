# Gate 5 report: live weather outlook

Date: 2026-12-26. Every number comes from reports/gate5.json. The scoring plan was committed before any score, and the test year was scored once. The gate condition is met: the accuracy comparison is committed and the failure tests pass.

The outlook estimates the share of departures that leave at least 15 minutes late, for each hub and hour of the next 24 hours. It never proposes a swap. It is a research demo and not an operational tool.

## Result on one full test year
The model learned from January 2024 to September 2025. It was tested on 540,792 flights from October 2025 to September 2026, on every day of that year. All forecasts were about one day old.

| Method | Squared error for each flight | Average miss of the hourly share, points |
|---|---|---|
| Weather outlook | 0.16231 | 10.07 |
| Same model without weather | 0.16426 | 10.42 |
| Thunderstorm rule | 0.16525 | 10.68 |
| Average rate for that hub and hour | 0.16521 | 10.69 |

1. The outlook is better than the average rate, but only slightly. It removes 1.75 percent of the squared error (95 percent interval 0.95 to 2.56).
2. Weather adds real information. Against the same model without weather it removes 1.18 percent (0.76 to 1.65).
3. The simple thunderstorm rule adds nothing. A day ahead forecast of a thunderstorm at one hour is too imprecise to use alone.
4. The outlook beats the average rate at all three hubs and in all three parts of the year.
5. A miss of 10 points for a single hour is large. Nobody should read one hour as an exact number.

## Where it is useful
The outlook is better at finding bad hours than at naming an exact share.

| Outlook said | Flights | Average rate for those hours | Actual late share |
|---|---|---|---|
| 0% to 10% | 92,006 | 11.9% | 10.6% |
| 10% to 15% | 113,981 | 16.5% | 15.7% |
| 15% to 20% | 109,874 | 21.1% | 20.2% |
| 20% to 25% | 91,378 | 23.8% | 24.6% |
| 25% to 30% | 59,697 | 24.7% | 27.7% |
| 30% to 40% | 50,704 | 25.6% | 34.0% |
| 40% or more | 23,152 | 27.6% | 47.8% |

When the outlook said 40 percent or more, 47.8 percent of flights left late, against a usual 27.6 percent. In quiet hours it is about 3 points too low. The test year had more late flights than the training months (21.67 against 20.09 percent).

## Live service
1. The outlook reads the Open-Meteo forecast for all hubs in one request. It keeps an answer for 30 minutes and waits at most 10 seconds.
2. Tests cover a timeout, a refused connection, an error answer, an empty answer, missing hours and a broken answer. Each gives "The weather outlook is unavailable now." and no numbers. A real request to an address that does not exist gave the same message.
3. An answer older than 30 minutes is never shown as a new one.
4. The live output shows the retrieval time, the measured accuracy, the data credit and the notice that this is a demo.
5. reports/outlook_saved.json is a dated copy for the public demo.

## What changed from the plan
1. The first plan was to train on summer 2026 only. The outlook goes live in December, so the data now covers all seasons. This was decided before any score.
2. The live page uses the usual traffic for each weekday and hour, because no live schedule is available. The test used the same rule.

## Limits
1. The live outlook covers the next 24 hours, so most of its forecasts are fresher than those in the test. The accuracy at shorter notice was not measured.
2. Cancelled flights are not in the share. On a very bad day many flights are cancelled, and the outlook does not show that.
3. The weather is for the hub only. Storms on the route or at the other airport are missing.
4. The outlook does not know about the delays already happening today.
5. Open-Meteo may change its weather models, and the accuracy could change with them.
