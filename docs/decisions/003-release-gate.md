# ADR 003 — Release checks and monitoring

Status: accepted for the Contract Review Assistant prototype.

## Decision

Require at least 80% red-flag recall at up to 20 passages per contract.
The Task 29 review budget allows about 30 minutes per agreement. Count each
labelled red-flag category once per contract. Finding it requires a selected
passage carrying the correct predicted tag. The lawyer owns the signing decision.

Keep families together. Train before 2010, validate in 2010–2014 and use
filings from 2015 onwards for the gate. [ADR 001](001-evaluation-protocol.md)
documents the exclusions. The gate checks the [configuration](../../config/config.yaml)
against the frozen reference, then checks the computed holdout hash and counts.
The random family split gave 88.02% recall on a different population.
The chronological test better reflects receiving later agreements.

## Alternatives and evidence

[Comparison runs](../rd2-mlflow-evidence.md) used the same filing-year scores
at both budgets. The 10-passage baseline found 593/792 risks (74.87%) and
814/2,156 highlights matched (37.76%). At 20 passages the pack found 677/792
risks (85.48%) and 1,047/4,233 highlights matched (24.73%). Choosing by
highlight relevance alone would favour the shorter pack and lose 84 detections.

The 95% bootstrap intervals at 20 passages were 82.37–88.63% for recall
and 22.12–27.44% for relevance. Resample 214 whole families with replacement
10,000 times using seed 3217. In each draw divide summed hits by summed
opportunities, then take the 2.5th and 97.5th percentiles across draws.
The cutoff applies to measured recall. The interval quantifies uncertainty.

The [80% gate passed](https://github.com/kurtabela06/ARI3217-Contract-Review/actions/runs/50853990891).
A [deliberate 90% test failed](https://github.com/kurtabela06/ARI3217-Contract-Review/actions/runs/50806380042)
before packaging. The stricter cutoff required 713 detections. Reconsider
the target if lawyers find that missed risks regularly change signing advice.

## Monitoring and authority

Total variation is half the sum of absolute differences in agreement-type
proportions between each period and training. It reached 87.27% in 2020
with 85.06% recall. Recall was lowest in 2017 at 81.33% with 59.54% variation.
All earlier years than 2020 stayed below 60% variation. Investigate monthly
variation at or above 70% and check lawyer-audited recall independently.
The [annual results](../../evidence/rd2-comparison.json) inform the threshold.
Monthly performance still needs validation.

Investigate the first monthly recall below 80%. Two consecutive audited
months below 80% trigger a retraining trial. This limits reactions to small
samples such as the 27 labelled risks in 2016. Review full agreements, as
sampling only highlights loses the denominator for missed risks.

Only the release engineer may move `champion` after legal operations approval.
Check a finished passing source run, API compatibility and bundle fingerprint.
Restart the API and confirm the expected model in both `/ready` and a synthetic
review. Restore the last verified version if either check fails.
