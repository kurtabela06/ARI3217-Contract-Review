# Contract Review Assistant — Model Card

## Model identity

- Registered model: `contract-review`, version 1.
- Source MLflow run: `a8f970acaf2248d69586ec23eb3e89ea`.
- Bundle SHA-256: `d48580f879a671592eac1a975c897ee8eec90d51d14783c22d6f8e87f8ccdac3`.

## Intended use

Prioritise cited passages for a lawyer conducting pre-signing contract review.
The lawyer verifies each highlight in context and owns the decision.

## Evaluation

The frozen filing-year evaluation uses contracts filed before 2010 for training,
2010–2014 for validation, and 2015 onward for testing. Version 1 surfaced
677 of 792 labelled red-flag contract–category pairs (85.48% recall) at a
budget of 20 passages per contract. The release cutoff was 80%.

Version 2 surfaced 679 of 792 pairs (85.73%) on the same holdout.
Its MLflow run is `83fd0980c78a47a291884409a9630877`.
The difference of two detections on one holdout warrants further evaluation.

## Limitations

Filing years are inferred from titles. The chronological evaluation excludes
franchise families and families whose dates are missing or cross split
boundaries. Performance on those contracts remains uncertain under this
protocol. Reviewers should check the full agreement for red flags beyond the
returned highlights.

## Serving and rollback

At startup, the API resolves the MLflow `champion` alias and verifies the fitted
bundle's fingerprint. `/ready` reports the loaded registry version. The
rollback demonstration verified version 1, then version 2, then version 1
again through `/ready`, with the same Docker image throughout.

## Peer review

Pending. Record reviewer feedback and any changes made.
