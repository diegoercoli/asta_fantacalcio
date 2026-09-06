---
name: predictor-abstraction
description: StatisticheService.get_summary_statistics is the auction signal; algorithm changes are the most likely future modification, so push it behind a SummaryPredictor Protocol
metadata:
  type: project
---

`src/ws/services/statistiche_service.py:87-133` implements exponential smoothing (alpha=0.65) with an n>=4 branch and arithmetic-mean fallback. A LinearRegression variant is preserved as a commented-out block at lines 135-195 — concrete evidence that the algorithm changes and that the user wants both variants kept available.

**Why:** CLAUDE.md explicitly calls out alpha as the "recency weight" used to tune which players the API surfaces, and explicitly says "don't delete [the LR variant] without checking with the user." This is the team's tuning knob.

**How to apply:** When reviewing this file, recommend extracting predictors behind a `SummaryPredictor` Protocol with `ExponentialSmoothingPredictor` / `LinearRegressionPredictor` / `ArithmeticMeanPredictor` implementations, so the commented variant becomes a real swap rather than dead code. Keep the season filter (`Mv > 0 and Pv > 10`) injectable too — it is policy, not algorithm. Also: only the LR predictor should import sklearn; the thin service should not pay that dependency cost.

Related: [[route-orchestration-smell]] — once the predictor is pluggable, the route can wire whichever variant is being A/B-tested.
