"""Attach the committed RD2 model card to the verified local MLflow version."""

import hashlib
from pathlib import Path
import subprocess
import tempfile

from mlflow import MlflowClient


SERVER = "http://127.0.0.1:5000"
MODEL = "contract-review"
VERSION = "1"
SOURCE_RUN = "a8f970acaf2248d69586ec23eb3e89ea"
CARD = Path("docs/rd2-model-card.md")


def main():
    contents = subprocess.check_output(["git", "show", f"HEAD:{CARD}"])
    if CARD.read_bytes() != contents:
        raise SystemExit("Local card differs from HEAD. Check git status.")

    client = MlflowClient(tracking_uri=SERVER, registry_uri=SERVER)
    version = client.get_model_version(MODEL, VERSION)
    if version.run_id != SOURCE_RUN:
        raise SystemExit("Unexpected source run for version 1.")

    previous = version.tags.get("model_card_uri")
    digest = hashlib.sha256(contents).hexdigest()
    directory = f"documentation/{digest}"
    path = f"{directory}/{CARD.name}"
    uri = f"runs:/{SOURCE_RUN}/{path}"

    if not any(item.path == path for item in client.list_artifacts(SOURCE_RUN, directory)):
        with tempfile.TemporaryDirectory() as temp:
            local = Path(temp) / CARD.name
            local.write_bytes(contents)
            client.log_artifact(SOURCE_RUN, str(local), artifact_path=directory)

    with tempfile.TemporaryDirectory() as temp:
        downloaded = client.download_artifacts(SOURCE_RUN, path, temp)
        if Path(downloaded).read_bytes() != contents:
            raise SystemExit("Downloaded card differs from the committed file.")

    current = client.get_model_version(MODEL, VERSION).tags.get("model_card_uri")
    if current != uri:
        if current != previous:
            raise SystemExit("Another update changed the card tag. Check MLflow.")
        client.set_model_version_tag(MODEL, VERSION, "model_card_uri", uri)

    if client.get_model_version(MODEL, VERSION).tags.get("model_card_uri") != uri:
        raise SystemExit("MLflow did not confirm the revised card tag.")
    print("Verified version 1 model card:", uri)


if __name__ == "__main__":
    main()
