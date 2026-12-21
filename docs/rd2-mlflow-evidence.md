# RDE2 — Release checks and MLflow evidence

## Registered candidates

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
[ADR 004](decisions/004-release-gate.md) for fingerprints, thresholds and interval estimates.

## Build evidence

| Check | Outcome |
|---|---|
| [Main CI at 84cee29](https://github.com/kurtabela06/ARI3217-Contract-Review/actions/runs/50862598477) | 34 tests passed. Validation covered 510 contracts, 13,823 annotations and 41 categories. Recall passed at 677/792 against 80%. |
| [Deliberate failure on PR 3](https://github.com/kurtabela06/ARI3217-Contract-Review/actions/runs/50806380042) | The same count failed the 90% demonstration cutoff before packaging. |
| [GHCR publication at 84cee29](https://github.com/kurtabela06/ARI3217-Contract-Review/actions/runs/50862598575) | The publisher verified its own fitted bundle and published tag `0.1.0-84cee29cfae8`. |

The two workflows trained independently. Their bundle hashes differed even
though the recall counts matched. Each checked the image against its own
input bundle. The local registry demonstration below used a separate image.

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

## Run locally

From the repository root, install the base environment in the
[README](../README.md#reproduce-the-release-check). Install the tracking
client into the same environment. Existing installations must reuse the
local `.env.mlflow` file paired with their PostgreSQL volume.

```bash
.venv/bin/python -m pip install -r requirements-tracking.txt
if [ ! -e .env.mlflow ]; then
    .venv/bin/python - <<'PY'
import os
import secrets

with os.fdopen(os.open(".env.mlflow", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as env:
    env.write("MLFLOW_DB_PASSWORD=" + secrets.token_hex(24) + "\n")
PY
fi

rd2_compose() {
    docker compose --env-file .env.mlflow \
      -f compose.mlflow.yaml -f compose.registry-api.yaml \
      -p contract-review-mlflow "$@"
}
rd2_compose up -d db mlflow
curl -fsS --retry 20 --retry-all-errors --retry-delay 2 http://127.0.0.1:5000/health
```

The MLflow UI listens on Ubuntu port 5000. To reach it from the Mac, keep
this SSH command running in a separate local terminal and open
`http://127.0.0.1:15000/`. Replace the username with your VM account.

```bash
ssh -N -p 2222 -o ExitOnForwardFailure=yes -L 127.0.0.1:15000:127.0.0.1:5000 YOUR_UBUNTU_USER@127.0.0.1
```

### Compare the two splits

The [archived comparison script](../evidence/methods/rd2_evidence.py) is
the exact source stored with the two comparison runs. The script hash is
recorded in [rd2-comparison.json](../evidence/rd2-comparison.json).
It expects a clean working tree and the local MLflow server. Running it
creates two new comparison runs with new IDs. Its optional registry checks
refer to the original local run IDs and the historical card URI. A revised
card URI will differ from that snapshot.

```bash
.venv/bin/python evidence/methods/rd2_evidence.py
```

For each tracked release candidate, use the following command on Ubuntu.
The standalone RDE1 command and hosted CI do not log to the VM's MLflow
server. The initial exploratory run predates Git tagging. Use the four
identified comparison and registry runs above for provenance.

```bash
MLFLOW_TRACKING_URI=http://127.0.0.1:5000 \
  .venv/bin/python -m contract_review.quality_gate --track --bundle-out models/rd2-candidate.joblib
```

### Serve an existing champion

The registry database and artefact volumes are local. A fresh registry needs
a passing, registered `contract-review` model and an approved `champion` alias
before this API can serve requests. A tracked run alone does not promote a
version. Use the [model card](rd2-model-card.md) for promotion checks.

```bash
rd2_compose up -d --build registry-api
curl -fsS --retry 15 --retry-all-errors --retry-delay 2 http://127.0.0.1:18889/ready
```

After an authorised alias change, restart with `rd2_compose restart registry-api`.
Check `/ready` and the model version returned by a synthetic `POST /review`.
The health endpoint alone can respond even when model loading failed.
