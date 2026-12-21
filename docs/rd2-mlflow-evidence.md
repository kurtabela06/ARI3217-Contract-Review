# RD2 Session 06 — MLflow evidence

| Registry version | MLflow run ID | Red flags found at 20 passages | Gate result |
|---|---|---|---|
| 1 | `a8f970acaf2248d69586ec23eb3e89ea` | 677/792 (85.48%) | PASS |
| 2 | `83fd0980c78a47a291884409a9630877` | 679/792 (85.73%) | PASS |

Both candidates used the frozen filing-year holdout and an 80% recall cutoff.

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

Verified MLflow model version tag `model_card_uri`:
`runs:/a8f970acaf2248d69586ec23eb3e89ea/documentation/rd2-model-card.md`.
