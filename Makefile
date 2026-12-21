PYTHON ?= .venv/bin/python
IMAGE ?= contract-review:rd2-local

.PHONY: lint test validate ci

lint:
	$(PYTHON) -m ruff check --select E9,F63,F7,F82 src tests

test:
	$(PYTHON) -m pytest -q

validate:
	$(PYTHON) -m contract_review.validate_data

ci:
	$(MAKE) lint
	$(MAKE) test
	$(MAKE) validate
	@set -eu; \
	bundle_dir=$$(mktemp -d); \
	trap 'rm -rf -- "$$bundle_dir"' EXIT; \
	$(PYTHON) -m contract_review.quality_gate --bundle-out "$$bundle_dir/model.joblib"; \
	docker build --target gated --build-context gated_model="$$bundle_dir" -t "$(IMAGE)" .; \
	host_sha=$$(sha256sum "$$bundle_dir/model.joblib" | cut -d ' ' -f 1); \
	image_sha=$$(docker run --rm --entrypoint sha256sum "$(IMAGE)" /app/models/model.joblib | cut -d ' ' -f 1); \
	test "$$host_sha" = "$$image_sha"; \
	printf 'Bundle fingerprint verified: %s\n' "$$host_sha"
