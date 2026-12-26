# Specification: Disruption Replay

Status: draft. Manisha approves this file before Gate 0 starts.

## Problem
I found nine public airline recovery agents. Several say they run on synthetic data, and the most complete one says it has measured no airline outcome. This project replays real days from federal flight records and asks one question: would the agent's plan have cut the delay minutes that were recorded?

## User
The main user is a airline operations controller.

## User stories
1. As an operations controller, I replay a past storm day hour by hour and see which flights fall behind next.
2. As an operations controller, I compare the agent's swaps with a simple rule and with no action.
3. As an operations controller, I approve or reject each swap and see the effect on later flights.

## Functional requirements
FR 01. The replay shows only information that was available at the chosen hour. Later delays stay hidden.

FR 02. The simulator passes a delay from one flight to the next flight of the same aircraft, after a minimum turnaround time.

FR 03. Swaps are allowed only between aircraft of the same type at the same airport.

FR 04. The agent proposes swaps through tools. The simulator alone calculates delay minutes.

FR 05. The same day, seed and plan always give the same result.

FR 06. Every plan states the crew and passenger limits that it cannot see.

FR 07. A person approves each swap before it enters the replay.

## Acceptance criteria
AC 01. The simulator is tested against recorded delays on normal days, and its error is published before any agent result.

AC 02. A leakage test proves that no field from after the decision hour reaches the agent.

AC 03. The report compares no action, a simple swap rule, an OR Tools optimizer, and the agent on the same 20 held out days.

AC 04. The report says clearly when the optimizer or the simple rule beats the agent.

## Out of scope
1. Live airline operations.
2. Private or employer data.
3. Any automatic decision without a person.

## Known risk
BTS shows the aircraft that flew. It does not show the airline's original plan or its reasons. It also has no crew or passenger data. The project can compare delay minutes with the recorded day. It cannot claim to beat the airline's controllers.
