FROM python@sha256:9aaa474097d094040649f2162a627c0049b408f52138d980916788d80f04802f AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml .
COPY src ./src
COPY config ./config

RUN pip install --no-cache-dir --no-deps .

EXPOSE 8888

CMD ["uvicorn", "contract_review.api:app", "--host", "0.0.0.0", "--port", "8888"]

FROM runtime AS gated
COPY --from=gated_model model.joblib /app/models/model.joblib

FROM runtime AS registry
COPY requirements-tracking.txt .
RUN pip install --no-cache-dir -r requirements-tracking.txt

FROM runtime AS standalone
RUN contract-train \
    && rm -rf /app/data /root/.cache/kagglehub
