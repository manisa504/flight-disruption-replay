# Evaluation plan: Disruption Replay

Freeze this file before Gate 1. Record later changes with a date and a reason.

## Metrics
Total delay minutes, flights over 15 minutes late, number of swaps, simulator error, invalid proposals, planning time, and cost per replayed day.

## Baselines
No action, a simple swap rule, and an OR Tools optimizer.

## Test cases
10 development days and 20 held out days, chosen by a written rule before any result is seen.

## Rules
1. Choose models and limits on validation data only.
2. Score the test split once.
3. Report confidence intervals for the main comparison.
4. List failures with examples.
5. Say clearly when a simpler method wins.
