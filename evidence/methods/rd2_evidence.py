"""Run from the root of ARI3217-Contract-Review using its virtual environment.

Logs two comparison runs to the local MLflow experiment. No registry writes,
model uploads, repository changes or contract text in the output.
"""
import gc
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

import numpy as np
import pandas as pd
import mlflow
from mlflow import MlflowClient

sys.path.insert(0, str(Path("src").resolve()))
from contract_review.config import load_settings
from contract_review.pipeline import run_pipeline
from contract_review.review import pack_eval

COUNTS = ["found", "present", "on target", "highlights"]
V1 = "a8f970acaf2248d69586ec23eb3e89ea"
V2 = "83fd0980c78a47a291884409a9630877"
OTHER = "eea28131ae9c479cb2d0d4e7612e9868"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def summary(rows):
    a, b, c, d = map(int, rows[COUNTS].sum())
    return dict(contracts=len(rows), found=a, present=b, recall=a / b,
                on_target=c, highlights=d, on_target_rate=c / d)


def analyse(contracts, packs):
    test = contracts.loc[contracts.split == "test", ["contract_id", "family", "year", "ctype"]]
    linked = test.merge(packs, on="contract_id", validate="one_to_one")
    if len(linked) != len(test):
        raise ValueError("Missing test contracts.")
    old = pd.read_csv("evidence/temporal-review-results.csv")
    def ordered(frame):
        return frame.set_index("contract_id")[COUNTS].sort_index()
    same = ordered(old).equals(ordered(linked))
    groups = linked.groupby("family")[COUNTS].sum().to_numpy()
    rng = np.random.default_rng(3217)
    samples = rng.integers(len(groups), size=(10000, len(groups)))
    totals = groups[samples].sum(axis=1)
    rates = totals[:, ::2] / totals[:, 1::2]
    intervals = np.quantile(rates, [0.025, 0.975], axis=0).T.tolist()
    train = contracts.loc[contracts.split == "train", "ctype"]
    train_mix = train.value_counts(normalize=True)
    periods = {}
    for year, part in linked.groupby("year"):
        mix = part.ctype.value_counts(normalize=True)
        tv = 0.5 * mix.sub(train_mix, fill_value=0).abs().sum()
        periods[int(year)] = dict(tv=float(tv), services=int((part.ctype == "Service").sum()),
                                  **summary(part))
    return dict(matches_archived_counts_by_contract=same, families=len(groups),
                recall_ci95=intervals[0], on_target_ci95=intervals[1],
                training_services=int((train == "Service").sum()), periods=periods,
                contract_8=summary(linked[linked.contract_id == 8]))


def comparison(protocol, settings, tags):
    flags = json.loads(Path(settings["red_flags_path"]).read_text())
    reference = json.loads(Path("evidence/temporal-evaluation-summary.json").read_text())
    expected = reference["holdout_sha256"]
    if protocol == "baseline":
        expected = Path("evidence/baseline-holdout-sha256.txt").read_text().strip()
    parameters = {k: settings[k] for k in ("seed", "negative_sample", "max_features")}
    with mlflow.start_run(run_name="rd2-comparison-" + protocol) as run:
        mlflow.set_tags({**tags, "evaluation_protocol": protocol, "purpose": "comparison"})
        mlflow.log_params({**parameters, "review_budget": 20, "target_recall": 0.80,
                           "evaluation_protocol": protocol})
        mlflow.log_artifact(str(Path(__file__).resolve()), artifact_path="method")
        result = run_pipeline(data_dir=settings["data_path"], evaluation_protocol=protocol,
                              **parameters)
        mlflow.set_tag("holdout_sha256", result["holdout_sha256"])
        if result["holdout_sha256"] != expected:
            raise ValueError("Holdout differs from the frozen reference. Check data and seed.")
        contracts = result["contracts"]
        if protocol == "temporal":
            if contracts.groupby("split").size().to_dict() != reference["partition_counts"]:
                raise ValueError("Unexpected temporal partitions.")
        packs = pack_eval(result["probabilities"], contracts, result["chunks"],
                          result["labels"], result["categories"], flags, "test",
                          budgets=(10, 20))
        selected = packs[packs.budget == 20]
        metrics = summary(selected)
        record = dict(run_id=run.info.run_id, holdout_sha256=expected, **metrics,
                      ten_passage_comparator=summary(packs[packs.budget == 10]))
        mlflow.log_metrics({**metrics, "red_flag_recall": metrics["recall"],
                            "knowledge_weight": float(result["weight"])})
        if protocol == "temporal":
            mlflow.log_params({"bootstrap_seed": 3217, "bootstrap_draws": 10000,
                               "test_start_year": 2015, "baseline_budget": 10})
            record.update(analyse(contracts, selected))
            for year, row in record["periods"].items():
                mlflow.log_metrics({"yearly_tv": row["tv"], "yearly_recall": row["recall"]},
                                   step=year)
        mlflow.log_dict(record, "comparison.json")
        return record


def registry_summary(client):
    info = {}
    for run_id in (OTHER, V1, V2):
        try:
            run = client.get_run(run_id)
            keys = ("git_commit", "git_worktree_dirty", "gate_result", "evaluation_protocol",
                    "holdout_sha256", "bundle_sha256")
            info[run_id] = dict(status=run.info.status, seed=run.data.params.get("seed"),
                                recall=run.data.metrics.get("red_flag_recall"),
                                **{k: run.data.tags.get(k) for k in keys})
        except Exception as exc:
            info[run_id] = type(exc).__name__
    try:
        version = client.get_model_version("contract-review", "1")
        info["champion"] = client.get_model_version_by_alias("contract-review", "champion").version
        uri = version.tags.get("model_card_uri")
        info["card_tag_matches"] = uri == f"runs:/{V1}/documentation/rd2-model-card.md"
        if info["card_tag_matches"]:
            import tempfile
            with tempfile.TemporaryDirectory() as temp:
                path = client.download_artifacts(V1, "documentation/rd2-model-card.md", temp)
                info["card_matches_git"] = digest(Path(path)) == digest(Path("docs/rd2-model-card.md"))
    except Exception as exc:
        info["registry_check"] = type(exc).__name__
    return info


def main():
    if not Path("config/config.yaml").exists():
        raise SystemExit("Run from the repository root.")
    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()
    if git("status", "--porcelain"):
        raise SystemExit("Working tree has changes. Review git status before logging results.")
    settings = load_settings()
    if (settings["seed"], settings["review_budget"], settings["target_recall"]) != (3217, 20, 0.8):
        raise SystemExit("Check seed, passage budget and recall threshold.")
    uri = "http://127.0.0.1:5000"
    try:
        with urllib.request.urlopen(uri + "/health", timeout=5) as response:
            print("Local MLflow HTTP", response.status)
    except OSError:
        raise SystemExit("Start the local MLflow server on Ubuntu port 5000 and try again.")
    mlflow.set_tracking_uri(uri)
    mlflow.set_registry_uri(uri)
    mlflow.set_experiment("contract-review")
    tags = dict(git_commit=git("rev-parse", "HEAD"), git_worktree_dirty="false",
                method_sha256=digest(Path(__file__)))
    for name in ("contracts", "spans", "questions"):
        path = Path(settings["data_path"]) / "processed" / f"29_{name}.parquet"
        tags[f"cuad_{name}_sha256"] = digest(path)
    print("RD2 EVIDENCE START")
    print(json.dumps(tags))
    print(json.dumps(registry_summary(MlflowClient())))
    for protocol in ("baseline", "temporal"):
        print(json.dumps({protocol: comparison(protocol, settings, tags)}), flush=True)
        gc.collect()
    print("RD2 EVIDENCE END")


if __name__ == "__main__":
    main()
