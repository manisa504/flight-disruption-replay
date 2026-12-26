# Gate 3 report: recovery agent

Date: 2026-12-26. Every number comes from reports/gate3.json and reports/agent_development_results.csv. "python -m disruption_replay.gate3" rebuilds both from the saved plans without calling a model. The gate condition is met: no invalid swap can enter the replay in the test suite.

These are development days. They are not the final result. The 20 held out days are still closed.

## Result on 10 development storm days
| Method | Delay minutes | Saved | Share of all delay | Swaps | Saved for each swap |
|---|---|---|---|---|---|
| No action | 733,785 | 0 | 0% | 0 | |
| Simple rule | 712,885 | 20,900 | 2.85% | 493 | 42.4 |
| OR Tools optimizer | 708,754 | 25,031 | 3.41% | 538 | 46.5 |
| Gemini agent | 709,329 | 24,456 | 3.33% | 508 | 48.1 |
| Perfect foresight (diagnostic) | 691,566 | 42,219 | 5.75% | 475 | 88.9 |

1. The agent does not beat the optimizer. It saves 575 fewer minutes over 10 days and wins on 5 of the 10. The mean daily difference is 0.09 percentage points in the optimizer's favor, and the 95 percent interval runs from 0.50 worse to 0.23 better. The two cannot be told apart on this sample.
2. The agent beats the simple rule on 9 of 10 days. The mean daily difference is 0.47 percentage points (0.13 to 0.79).
3. The agent makes 30 fewer swaps than the optimizer, which is 6 percent. Each of its swaps saves about 1.6 minutes more. This difference is small and was not tested for chance.

## What the agent adds
The optimizer was asked for its choice at each of the 135 decisions where the agent had a legal swap to consider, from the same view.
1. In 60 decisions both chose exactly the same swaps. Of the agent's 534 planned swaps, 440 (82 percent) were also the optimizer's choice.
2. The agent's plans had a lower predicted saving: 48,234 minutes against 52,115.
3. The agent therefore mostly finds the same answer as a free solver that needs less than a second for each day. The agent needs 5 to 9 minutes for each day.
4. Every reason came from the model and passed the number check. Most reasons only repeat the predicted saving, for example "Saves 108 minutes for flight 844". They explain little that the table of facts does not already show.

## How the agent works
1. gemini-3.8-flash can call four tools: read the state, list legal swaps, test a plan and submit a plan. It has 6 steps for each decision.
2. Code builds the list of legal swaps, checks each proposal, and replaces any reason that holds a number no tool returned.
3. The agent has the same view, forecasts and limits as the other methods. Code approves every legal swap in this test. The review tool asks a person.
4. Every plan is saved in reports/plans/development, and scores come only from replaying the saved file. Two runs gave identical files.

## Reliability and cost
1. The agent submitted a plan in all 135 decisions with a legal swap. The other 15 decisions had none, and no model was called.
2. Code refused none of its proposals. 26 planned swaps were later not applied, because a cancellation meant that the aircraft was not at the airport. The optimizer had 34 and the simple rule 32.
3. The run used 2,366,684 tokens. The project ledger counts $6.36, at prices set higher than the listed ones on purpose. The real charge was not read from the account.

## What failed or changed
1. Vertex AI refused Gemini on the free trial account. The agent now uses the Gemini API with a key.
2. In the first live test the agent used all 6 steps comparing options and submitted nothing, twice. The instructions now state the limit, each tool result shows the steps left, and the last step allows only a submission.
3. That fix was made while looking at July 10, which is one of the 10 days. The agent did not change after that day was planned. A request timeout and retry were added.

## Limits
1. The limits in reports/gate2.md apply here too: the saving is simulated, and swaps carry no cost for crews, gates or maintenance.
2. Each day was planned once. A language model can give another plan on a second run, and this spread was not measured.
3. The strict test, where both aircraft must end the night at the same airport, was not run for the agent.

## Effect on Gate 4
The held out test will probably show a tie between the agent and the optimizer. The result will be published either way. The agent, its instructions and the model name must not change before that run.
