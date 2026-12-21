"""Score a candidate on the frozen filing-year holdout."""

import argparse
import json
from pathlib import Path

from contract_review.artifacts import build_bundle, save_bundle
from contract_review.config import load_settings
from contract_review.pipeline import run_pipeline
from contract_review.review import pack_eval


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-out", type=Path)
    args = parser.parse_args()
    settings = load_settings()
    reference = json.loads(
        Path("evidence/temporal-evaluation-summary.json").read_text(encoding="utf-8")
    )

    budget = settings["review_budget"]
    target = settings["target_recall"]
    if budget != reference["review_budget"]:
        raise SystemExit("GATE ERROR: review budget differs from the frozen reference.")

    result = run_pipeline(
        data_dir=settings["data_path"],
        seed=settings["seed"],
        negative_sample=settings["negative_sample"],
        max_features=settings["max_features"],
        evaluation_protocol="temporal",
    )

    counts = result["contracts"].groupby("split").size().to_dict()
    if counts != reference["partition_counts"]:
        raise SystemExit("GATE ERROR: partition counts differ from the frozen reference.")
    if result["holdout_sha256"] != reference["holdout_sha256"]:
        raise SystemExit("GATE ERROR: holdout fingerprint differs from the frozen reference.")

    red_flags = json.loads(
        Path(settings["red_flags_path"]).read_text(encoding="utf-8")
    )
    packs = pack_eval(
        result["probabilities"],
        result["contracts"],
        result["chunks"],
        result["labels"],
        result["categories"],
        red_flags,
        "test",
        budgets=(budget,),
    )
    found = int(packs["found"].sum())
    present = int(packs["present"].sum())
    if present == 0:
        raise SystemExit("GATE ERROR: the holdout contains no labelled red flags.")

    recall = found / present
    passed = recall >= target
    verdict = "PASS" if passed else "FAIL"
    print(
        f"GATE {verdict}: {found}/{present} red flags found "
        f"({recall:.2%}) at {budget} passages; minimum {target:.2%}."
    )
    if passed and args.bundle_out is not None:
        save_bundle(build_bundle(result, settings), args.bundle_out)
        print(f"Passing bundle saved to {args.bundle_out}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
