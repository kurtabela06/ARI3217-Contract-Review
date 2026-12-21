"""Load a verified Contract Review bundle from MLflow."""

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from mlflow import MlflowClient

from contract_review.artifacts import load_bundle


def load_registered_bundle(tracking_uri, model_name, alias="champion"):
    """Resolve the alias once and load the exact numbered version."""
    client = MlflowClient(tracking_uri=tracking_uri, registry_uri=tracking_uri)
    model_version = client.get_model_version_by_alias(model_name, alias)

    if not model_version.run_id:
        raise ValueError("The registered version has no source run.")

    run = client.get_run(model_version.run_id)
    expected_sha = run.data.tags.get("bundle_sha256")
    if run.data.tags.get("gate_result") != "PASS" or not expected_sha:
        raise ValueError("The source run must have passed and recorded a bundle fingerprint.")

    with TemporaryDirectory() as directory:
        bundle_path = Path(client.download_artifacts(
            model_version.run_id, "model/model.joblib", directory
        ))
        with bundle_path.open("rb") as stream:
            actual_sha = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual_sha != expected_sha:
            raise ValueError("The downloaded bundle fingerprint differs from the source run.")

        bundle = load_bundle(bundle_path)

    return bundle, model_version.version, actual_sha
