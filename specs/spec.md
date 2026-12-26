# Specification: Disruption Replay

Status: approved on 2026-12-26, with the changes listed at the end.

## Problem
I found nine public airline recovery agents. Several say they run on synthetic data, and the most complete one says it has measured no airline outcome. This project replays real days from federal flight records and asks one question: would the agent's plan have cut the delay minutes that were recorded?

## User
The main user is an airline operations controller.

## User stories
1. As an operations controller, I replay a past storm day hour by hour and see which flights fall behind next.
2. As an operations controller, I compare the agent's swaps with a simple rule and with no action.
3. As an operations controller, I approve or reject each swap and see the effect on later flights.

## Functional requirements
FR 01. The replay shows only information that was available at the chosen hour. Later delays stay hidden. Each fact has a time when it becomes visible:
1. An actual departure or arrival time is visible once that time has passed.
2. A cancellation is visible at the scheduled departure time, because BTS does not record when it was decided.
3. Observed weather is visible at its observation time.
4. A forecast is visible at its issue time.

FR 02. The simulator passes a delay from one flight to the next flight of the same aircraft, after a minimum turnaround time.

FR 03. Swaps are allowed only between aircraft of the same type at the same airport. Same type means the same model group in reports/aircraft_types.csv, which comes from the FAA registry. Wide body aircraft are not swapped. An aircraft that is scheduled to sit for 4 hours or more is not swapped, because BTS omits international flights and the aircraft may be away.

FR 04. The agent proposes swaps through tools. The simulator alone calculates delay minutes.

FR 05. The same day, seed and plan always give the same result. This applies to the simulator with a stored plan. Every agent plan is saved and replayed from its file, because a language model can vary.

FR 06. Every plan states the crew and passenger limits that it cannot see.

FR 07. In the app, a person approves each swap before it enters the replay. In the scored test, code approves every legal swap from every method, and the report says so.

FR 08. The simple rule, the optimizer and the agent receive the same forecasts, so no method has an information advantage.

FR 09. A live weather outlook shows a delay risk for each hub and hour. It never proposes a swap, because the project has no live flight data.

FR 10. The outlook shows when its data was retrieved and its measured accuracy. It says that data is unavailable when the weather service fails.

FR 11. No method may cancel a flight or restore a cancelled flight. Cancelled flights are counted separately from delay minutes.

## Acceptance criteria
AC 01. The simulator is tested against recorded delays on normal days, and its error is published before any agent result.

AC 02. A leakage test proves that no field from after the decision hour reaches the agent.

AC 03. The report compares no action, a simple swap rule, an OR Tools optimizer, and the agent on the same 20 held out days.

AC 04. The report says clearly when the optimizer or the simple rule beats the agent.

AC 05. The outlook is scored on past days that were not used to build it. The report compares it with the average delay rate for that hub and hour, and with a rule based on thunderstorm forecasts.

## Out of scope
1. Live airline operations. The weather outlook is the only live feature.
2. Private or employer data.
3. Any automatic decision without a person.

## Known risk
BTS shows the aircraft that flew. It does not show the airline's original plan or its reasons. It also has no crew or passenger data. The project can compare delay minutes with the recorded day. It cannot claim to beat the airline's controllers.

The recorded day already includes the airline's own swaps. All four methods are therefore compared inside the simulator, and the recorded day only measures simulator error. This limit appears next to the main result.

## Changes approved on 2026-12-26
1. Gate 0 uses DuckDB on a local computer. The BigQuery load moves to the Google Cloud gate.
2. FR 01, FR 03, FR 05 and FR 07 are more precise. FR 08 to FR 11 and AC 05 are new.
3. Gate 5 is now the live weather outlook. Later gates moved up by one.
4. FR 03 limits swaps to narrow body aircraft without long gaps. This change was accepted with the GO for Gate 1.
5. The first video is a generic two minute Blender film with no measured result.
6. The agent uses the Gemini API with a key. Google Cloud is used for deployment only.
7. A side study predicts the storm of December 20, 2026 at Portland and Seattle. It is in reports/winter.md and is separate from the scored test.
8. The agent is scored on the 10 development days only. Manisha closed the model budget before Gate 4, so no model is called on the held out days. No claim about the agent rests on held out days.
