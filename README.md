# Contract Review Assistant

**ARI3217 · Task 29 · Kurt Abela**

The assistant selects up to 20 cited passages for a lawyer reviewing a commercial
agreement before signing. It prioritises 14 risk categories. The lawyer checks
the full agreement and makes the decision.

## Reflective diary

| Entry | Investigation | Evidence |
|---|---|---|
| RDE1 · Sessions 01–04 | Package the supplied CUAD baseline, serve it in Docker and measure the service. | [Measurements](docs/evidence-index.md) · [Architecture](docs/architecture.md) · [Reproduction](docs/rd1-reproduction.md) |
| RDE2 · Sessions 05–06 | Compare random and forward splits, enforce a release gate and demonstrate MLflow rollback. | [Runs and screenshots](docs/rd2-mlflow-evidence.md) · [Model card](docs/rd2-model-card.md) · [Release decision](docs/decisions/004-release-gate.md) |

The [submission folder](docs/submission/) holds the reports and slides.
The [RDE1 report](<docs/submission/RDE1 - Contract Review Assistant Report.pdf>)
and [RDE1 slides](<docs/submission/RDE1 - Contract Review Assistant Slides.pdf>)
document the original service.

## Reproduce the release check

The recorded environment used Ubuntu on ARM64, Python 3.14.4, GNU Make
and Docker with BuildKit. The [data loader](src/contract_review/data.py)
uses cached CUAD files or downloads them on first use. See the
[dataset and environment notes](docs/rd1-reproduction.md#reproduce-the-baseline).

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-ci.txt
.venv/bin/python -m pip install --no-deps -e .
make ci
```

The [Makefile](Makefile) runs lint, tests, validation and the quality gate
in order. The gate checks the [holdout configuration](config/config.yaml)
and the [frozen reference](evidence/temporal-evaluation-summary.json).
A passing build packages the checked bundle and verifies its SHA-256 inside
the image. [GitHub Actions](.github/workflows/ci.yml) runs on pushes and
pull requests. The [publisher](.github/workflows/publish-image.yml)
performs its own checked build on pushes to main.

## What the model found

| Family split | Test contracts | Red flags found at 20 | Highlights on target |
|---|---:|---:|---:|
| Random | 99 | 316/359 (88.02%) | 506/1,925 (26.29%) |
| Filing year, 2015 onwards | 220 | 677/792 (85.48%) | 1,047/4,233 (24.73%) |

The release rule requires at least 80% recall on later filings. Both
comparisons use the same passage limit and different test populations.
[Comparison results](evidence/rd2-comparison.json) include the ten-passage
baseline, family bootstrap intervals and annual drift measurements.

## Choose a service

| Docker target | Model source | How to run it |
|---|---|---|
| `standalone` | Trains the original grouped baseline during an uncached build. | [RDE1 service and Grafana](docs/rd1-reproduction.md#run-the-docker-service) |
| `gated` | Copies the passing filing-year bundle into the image. | `make ci` builds `contract-review:rd2-local`. The main publisher pushes its own version to GHCR. |
| `registry` | Loads and verifies the MLflow champion at API startup. | [MLflow setup, tracking and readiness](docs/rd2-mlflow-evidence.md#run-locally) |

## Repository guide

- [Source package](src/contract_review/) and [notebook client](notebooks/contract_review.ipynb)
- [Tests](tests/), [reproduction scripts](scripts/) and [monitoring configuration](monitoring/)
- [Data findings](docs/data-findings.md), [online and batch comparison](docs/capability-pattern-comparison.md) and [AI Act assessment](docs/ai-act-classification.md)
- [RDE1 reflection](docs/personal-reflection.md) and [AI-use disclosure](docs/ai-use-disclosure.md)
- Decision records for [evaluation](docs/decisions/001-evaluation-protocol.md), [notebook outputs](docs/decisions/002-notebook-output-policy.md), [storage](docs/decisions/003-review-storage.md) and [release checks](docs/decisions/004-release-gate.md)

Keep local environment files, datasets, model bundles, review databases
and contract excerpts out of new commits. The notebook decision records
the handling of historical outputs.
