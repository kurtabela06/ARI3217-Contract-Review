"""HTTP interface for the fitted contract review assistant."""

import sqlite3
import hashlib
import logging
import os
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from contract_review.monitoring import INPUT_CHARACTERS, install_monitoring
from contract_review.storage import save_review
from contract_review.artifacts import load_bundle
from contract_review.config import load_settings
from contract_review.inference import score_contract
from contract_review.logging_setup import setup_logging
from contract_review.review import review_pack

settings = load_settings()
setup_logging(settings["log_level"])
logger = logging.getLogger(__name__)

model_source = os.environ.get("CONTRACT_REVIEW_MODEL_SOURCE", "file")
registry_version = None
bundle = None
model_version = None

if model_source == "registry":
    from contract_review.registry import load_registered_bundle

    try:
        bundle, registry_version, bundle_sha = load_registered_bundle(
            os.environ["MLFLOW_TRACKING_URI"], "contract-review"
        )
    except Exception:
        logger.exception("Could not load the MLflow champion")
    else:
        model_version = f"contract-review/{registry_version}:{bundle_sha[:12]}"
elif model_source == "file":
    model_path = Path(settings["model_path"])
    bundle = load_bundle(model_path)
    bundle_sha = hashlib.sha256(model_path.read_bytes()).hexdigest()
    model_version = f'{bundle["package_version"]}:{bundle_sha[:12]}'
else:
    raise ValueError(f"Unknown model source: {model_source}")

if model_version is not None:
    logger.info("Loaded serving bundle version %s", model_version)

app = FastAPI(title="Contract Review Assistant")
install_monitoring(app)

class ReviewRequest(BaseModel):
    text: str = Field(min_length=1)


@app.get("/health")
def health():
    return {"status": "ok", "model_version": model_version}


def require_model():
    if bundle is None:
        raise HTTPException(status_code=503, detail="Review model is unavailable.")


@app.get("/ready")
def ready():
    require_model()
    return {
        "status": "ready",
        "model_source": model_source,
        "registry_version": registry_version,
        "model_version": model_version,
    }


@app.post("/review")
def review(item: ReviewRequest):
    require_model()
    if not item.text.strip():
        raise HTTPException(
            status_code=422,
            detail="Contract text must not be blank.",
        )

    INPUT_CHARACTERS.observe(len(item.text))

    request_id = uuid.uuid4().hex
    scored = score_contract(item.text, bundle)
    chunks = scored["chunks"]
    probabilities = scored["probabilities"]

    pack = review_pack(
        probabilities,
        chunks,
        0,
        bundle["categories"],
        bundle["red_flags"],
        bundle["review_budget"],
    )

    highlights = []
    found_categories = set()

    for index, tags in pack.items():
        start = int(chunks.loc[index, "start"])
        end = int(chunks.loc[index, "end"])
        categories = [
            {
                "category": bundle["categories"][tag],
                "probability": float(probabilities[index, tag]),
            }
            for tag in sorted(tags)
        ]
        found_categories.update(
            entry["category"] for entry in categories
        )

        highlights.append({
            "start": start,
            "end": end,
            "text": scored["masked_text"][start:end],
            "categories": categories,
            "citation": f"[{request_id}:{start}-{end}]",
        })

    logger.info(
        "Review %s model=%s characters=%d highlights=%d",
        request_id, model_version, len(item.text), len(highlights),
    )
    result = {
        "request_id": request_id,
        "model_version": model_version,
        "review_budget": bundle["review_budget"],
        "highlights": highlights,
        "not_found_in_highlights": sorted(
            set(bundle["red_flags"]) - found_categories
        ),
        "notice": (
            "Highlights support human review, not legal advice. "
            "Not found in highlights does not establish absence."
        ),
    }

    try:
        save_review(result)
    except (OSError, sqlite3.Error):
        logger.error(
            "Review storage failed request_id=%s model=%s",
            request_id,
            model_version,
        )
        raise HTTPException(
            status_code=503,
            detail="Review storage unavailable. Please retry later.",
        ) from None

    return result
