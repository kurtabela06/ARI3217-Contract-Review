"""Check the configured CUAD data before model fitting."""

import sys

from pandas.api.types import is_integer_dtype

from contract_review.chunking import make_chunks
from contract_review.config import load_settings
from contract_review.data import load_cuad
from contract_review.labelling import label_chunks
from contract_review.validation import (
    invalid_annotation_offsets,
    validate_clause_coverage,
)


def validate_dataset(contracts, spans, questions):
    """Check table structure, annotation locations, and passage coverage."""
    tables = (
        ("contracts", contracts, {"contract_id", "title", "text"}),
        ("annotations", spans, {"contract_id", "category", "start", "end"}),
        ("questions", questions, {"category", "question"}),
    )
    for name, frame, required in tables:
        missing = required.difference(frame.columns)
        if missing:
            raise ValueError(f"{name} missing columns: {', '.join(sorted(missing))}")
        if frame.empty:
            raise ValueError(f"{name} must contain at least one row.")

    if contracts.contract_id.isna().any() or not contracts.contract_id.is_unique:
        raise ValueError("Contract IDs must be present and unique.")
    if not all(is_integer_dtype(spans[column]) for column in ("start", "end")):
        raise ValueError("Annotation offsets must be integers.")

    invalid_count = int(invalid_annotation_offsets(contracts, spans).sum())
    if invalid_count:
        raise ValueError(f"{invalid_count} annotations have invalid offsets or contract IDs.")

    categories = questions.category
    if categories.isna().any() or not categories.is_unique:
        raise ValueError("Question categories must be present and unique.")
    if not spans.category.isin(categories).all():
        raise ValueError("Annotations refer to unknown categories.")

    _, coverage = label_chunks(make_chunks(contracts), spans, categories.tolist())
    return validate_clause_coverage(coverage)


def main():
    settings = load_settings()
    try:
        contracts, spans, questions = load_cuad(settings["data_path"])
        cut_share = validate_dataset(contracts, spans, questions)
    except ValueError as exc:
        print(f"Data validation failed: {exc}", file=sys.stderr)
        return 1

    print(
        f"Data validation passed: {len(contracts)} contracts, "
        f"{len(spans)} annotations, {len(questions)} categories, "
        f"{cut_share:.2%} clause-cut share."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
