# RD2 Session 06 — MLflow evidence

| Registry version | MLflow run ID | Red flags found at 20 passages | Gate result |
|---|---|---|---|
| 1 | `a8f970acaf2248d69586ec23eb3e89ea` | 677/792 (85.48%) | PASS |
| 2 | `83fd0980c78a47a291884409a9630877` | 679/792 (85.73%) | PASS |

Both candidates used the frozen filing-year holdout and an 80% recall cutoff.

## Comparison runs

Both runs used [20c356c](https://github.com/kurtabela06/ARI3217-Contract-Review/commit/20c356cf515d5efca86d3ebea1117026d8d658a9)
with a clean checkout and seed 3217. The source runs for registered versions
1 and 2 used commits `bb8400e` and `797dd6a` with seeds 3217 and 3218 respectively.

| Evaluation | MLflow run ID | Recall at 20 | Matching highlights |
|---|---|---|---|
| Random families | `f0c74feaeeac4e398d2c8514f7401a26` | 316/359 | 506/1925 |
| Filing year | `eec73d6254444614824f5409fdac44f8` | 677/792 | 1047/4233 |

The filing-year rerun matched the archived counts for all 220 contracts.
Each run stores `method/rd2_evidence.py` and `comparison.json` in MLflow.
See the [comparison data](../evidence/rd2-comparison.json) and
[ADR 003](decisions/003-release-gate.md) for fingerprints, thresholds and interval estimates.

## Promotion and rollback

On each restart, I waited for `/ready` to report the loaded registry version.

| Step | Model reported by `/ready` |
|---|---|
| Before promotion | `contract-review/1:d48580f879a6` |
| After pointing `champion` to version 2 and restarting | `contract-review/2:cb5ea07bc233` |
| After restoring `champion` to version 1 and restarting | `contract-review/1:d48580f879a6` |

Docker image ID before promotion and after rollback:
`sha256:dc2e876077cb5cd178cc1fdb325466865f7eed6cffb71ac0995a96d036696dcb`.

A synthetic review confirmed that the registry-backed Docker API could serve
version 1 from an image with no fitted bundle inside it.

## Model card

[Version 1 model card](rd2-model-card.md).

At the verified comparison checkout `20c356c`, the downloaded card matched Git and the MLflow model version tag was `model_card_uri`:
`runs:/a8f970acaf2248d69586ec23eb3e89ea/documentation/rd2-model-card.md`.

The screenshots document the comparison checkout before the monitoring
plan was added to the card.

- [Five completed MLflow runs](../evidence/rd2-mlflow-runs.webp)
- [Both registered versions and the champion alias](../evidence/rd2-mlflow-registry.webp)
- [Version 1 source run and model card artefact](../evidence/rd2-mlflow-card.webp)

After merging a revised card, run `.venv/bin/python scripts/sync_rd2_model_card.py`
from the repository root with the local MLflow server running on port 5000.
The script uploads a separate copy under a content-specific path and verifies
the downloaded bytes before updating the version 1 tag. The original artefact
remains available at the historical URI above.
