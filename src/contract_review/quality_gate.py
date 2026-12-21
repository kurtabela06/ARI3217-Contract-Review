"""Score a candidate on the frozen filing-year holdout."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from contract_review.artifacts import build_bundle, save_bundle
from contract_review.config import load_settings
from contract_review.pipeline import run_pipeline
from contract_review.review import pack_eval


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-out", type=Path)
    parser.add_argument("--track", action="store_true", help="Log the gate run to MLflow.")
    args = parser.parse_args()
    if not args.track:
        return evaluate(args)

    import os

    import mlflow

    mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
    mlflow.set_experiment("contract-review")
    with mlflow.start_run(run_name="filing-year-quality-gate") as run:
        print(f"MLflow run ID: {run.info.run_id}", flush=True)
        return evaluate(args, tracking=mlflow)


def evaluate(args, tracking=None):
    settings = load_settings()
    reference = json.loads(
        Path("evidence/temporal-evaluation-summary.json").read_text(encoding="utf-8")
    )

    expected_period = f"{settings['holdout_start_year']} onwards"
    if expected_period != reference["periods"]["test"]:
        raise SystemExit("GATE ERROR: configured holdout start differs from the frozen reference.")
    if settings["holdout_sha256"] != reference["holdout_sha256"]:
        raise SystemExit("GATE ERROR: configured holdout hash differs from the frozen reference.")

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
    if tracking is not None:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip()
        working_tree = subprocess.check_output(
            ["git", "status", "--porcelain"], text=True
        )
        tracking.set_tags({
            "git_commit": commit,
            "git_worktree_dirty": str(bool(working_tree)).lower(),
        })

        processed = Path(settings["data_path"]) / "processed"
        for name in ("contracts", "spans", "questions"):
            dataset_file = processed / f"29_{name}.parquet"
            with dataset_file.open("rb") as stream:
                fingerprint = hashlib.file_digest(stream, "sha256").hexdigest()
            tracking.set_tag(f"cuad_{name}_sha256", fingerprint)

        tracking.log_params({
            "review_budget": budget,
            "target_recall": target,
            "seed": settings["seed"],
        })
        tracking.log_metrics({
            "red_flag_recall": recall,
            "red_flags_found": found,
            "red_flags_present": present,
        })
        tracking.set_tags({
            "evaluation_protocol": "temporal",
            "holdout_sha256": result["holdout_sha256"],
            "gate_result": verdict,
        })

    if passed and args.bundle_out is not None:
        save_bundle(build_bundle(result, settings), args.bundle_out)
        print(f"Passing bundle saved to {args.bundle_out}")
        if tracking is not None:
            with args.bundle_out.open("rb") as stream:
                bundle_sha = hashlib.file_digest(stream, "sha256").hexdigest()
            tracking.log_artifact(str(args.bundle_out), artifact_path="model")
            tracking.set_tag("bundle_sha256", bundle_sha)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
