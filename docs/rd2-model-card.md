# Contract Review Assistant — Model Card

## Model identity

- Registered model: `contract-review`, version 1.
- Source MLflow run: `a8f970acaf2248d69586ec23eb3e89ea`.
- Bundle SHA-256: `d48580f879a671592eac1a975c897ee8eec90d51d14783c22d6f8e87f8ccdac3`.

## Intended use

Prioritise cited passages for a lawyer conducting pre-signing contract review.
The lawyer verifies each highlight in context and owns the decision.

## Data and scope

CUAD contains commercial agreements from US SEC EDGAR filings. The labels
reflect US drafting practices. The 14 priority categories are a triage
assumption. Their relevance depends on the client and the transaction.
The assistant provides review support. The lawyer supplies legal advice.

## Evaluation

The frozen filing-year evaluation uses contracts filed before 2010 for training,
2010–2014 for validation, and 2015 onward for testing. Version 1 surfaced
677 of 792 labelled red-flag contract–category pairs (85.48% recall) at a
budget of 20 passages per contract. The release cutoff was 80%.

Version 2 surfaced 679 of 792 pairs (85.73%) on the same holdout.
Its MLflow run is `83fd0980c78a47a291884409a9630877`.
The difference of two detections on one holdout warrants further evaluation.

The earlier filing-year evaluation recorded **24.73% of highlights on
target** at the same 20-passage budget. A selected passage counts as on target
when at least one of its predicted red-flag tags matches a reference label for
that passage. The score divides the number of matching passages by the total
number of selected passages. The version 1 MLflow gate recorded recall.
The on-target figure comes from the earlier
[evaluation summary](https://github.com/kurtabela06/ARI3217-Contract-Review/blob/6b4c780911c5502c9cbb979bfef143670522b86a/evidence/temporal-evaluation-summary.json).

## Limitations

Filing years are inferred from titles. The chronological evaluation excludes
franchise families and families whose dates are missing or cross split
boundaries. Performance on those contracts remains uncertain under this
protocol. Reviewers should check the full agreement for red flags beyond the
returned highlights.

A franchise family is a contract group that includes at least one agreement
classified as franchise. The supplied notebook treats franchise agreements as
a separate holdout, so their families are excluded from this filing-year
evaluation.

The [category results](https://github.com/kurtabela06/ARI3217-Contract-Review/blob/84cee29cfae8dfc2777ed159c42fcf9257114f4a/evidence/temporal-category-results.csv)
show fewer than ten positive test contracts for four categories, including
seven for Most Favored Nation. Aggregate recall can hide misses on those
rare categories. Verify these obligations against the original agreement.

## Monitoring plan

Each month, legal operations should compare intake by agreement type against
the pre-2010 training mix. Investigate total variation of at least 70%.
Obtain agreement types at intake and sample full agreements for independent
lawyer review. The current service dashboard tracks traffic, latency and
input length. Measuring recall also requires those independent labels.

Investigate the first monthly red-flag recall result below 80% at 20 passages.
Start a retraining trial after two consecutive audited months below 80%.
A month with no labelled risks has undefined recall and needs further sampling.
Only the release engineer may move `champion` after legal operations approves
the candidate. Verify readiness and a synthetic review after every switch.

## Serving and rollback

At startup, the API resolves the MLflow `champion` alias and verifies the fitted
bundle's fingerprint. `/ready` reports the loaded registry version. The
rollback demonstration verified version 1, then version 2, then version 1
again through `/ready`, with the same Docker image throughout.

Before moving `champion`, check that the target version has a finished
source run with `gate_result=PASS`, that its bundle is compatible with the
deployed API, and that the downloaded file matches the recorded fingerprint.
Version 1 was the previously verified fallback in this demonstration.

## Model card revisions

The revised card includes the measured on-target rate and its scoring rule,
explains the franchise-family exclusion and describes how to verify a
rollback target. The monitoring plan records the release responsibilities
and the conditions for investigation and retraining.
