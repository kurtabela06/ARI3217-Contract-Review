# ADR 005 — Represent clause knowledge as RDF

## Decision

Reuse the Task 29 clause taxonomy and lexicon in an RDF graph stored as Turtle.
Use the notebook's namespace, https://ari3217.example/contract-review#, and
preserve its category IDs across releases.

## Schema

A ClauseCategory has a stable ID, a preferred label, a definition and a review
tier. It can also have search phrases, an answer format, an alternate label and
a link to a Group. The category links are exceptionTo, refines, contrastsWith,
relatedTo and dependsOn. Keep their source and target directions as defined
in the notebook. Queries can follow a link in either direction when needed.

Start with the taxonomy and lexicon. Contract-specific party and obligation
records have a separate lifecycle and will need their own validation rules.

## Alternative and trade-off

A CSV of category relationships and a category lookup table could answer the
three questions with Python joins and traversal. The files would be easy to
inspect, but traversal and validation rules would need their own code.

RDF preserves the supplied taxonomy and lets us query links with SPARQL and
validate the graph with SHACL. It adds syntax and tooling to learn. Reconsider
the choice if the graph stays a fixed lookup list and we stop needing shared
queries or validation rules.

## Acceptance checks

Check the three expected answers in
[the competency questions](../rd3-competency-questions.md).
The first release will record a fingerprint so we can verify its contents
when restoring it.
