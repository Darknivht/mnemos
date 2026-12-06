# MNEMOS backend — Render (free Docker web service) image.
#
# Render free web services: 512 MB RAM, 0.1 CPU, sleep after 15 minutes without
# traffic. This Dockerfile mirrors deploy/huggingface/Dockerfile but listens on
# Render's injected $PORT instead of a fixed 7860.
#
# MEMORY WARNING: torch + sentence-transformers may exceed 512 MB at runtime.
# If the service is killed for memory, see DEPLOYMENT_GUIDE.md
# 'Free hosting: slim the embedding stack' before switching hosts.
#
# BUILD CONTEXT: the CONTENTS of backend/ (Render `dockerContext: ./backend`),
# so pyproject.toml and uv.lock sit next to this file at build time.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/hf-cache \
    FASTEMBED_CACHE_PATH=/opt/hf-cache/fastembed

WORKDIR /app

# uv for locked, reproducible installs.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml uv.lock ./
COPY src ./src

# Install the project + locked runtime deps (no dev group, no editable install).
RUN uv sync --frozen --no-dev --no-editable

ENV PATH="/app/.venv/bin:$PATH"

# Non-root runtime user; uid pinned so the cache owner is stable across rebuilds.
RUN useradd --create-home --uid 10001 mnemos \
    && mkdir -p /opt/hf-cache \
    && chown -R mnemos:mnemos /opt/hf-cache
USER mnemos

# Pre-download the ONNX embedding weights at build time (ADR-011/ADR-016): a
# cold start costs a model load, not a ~90 MB download.
RUN python -c "from mnemos.integrations.embeddings import EMBEDDING_MODEL_ID as mid; from fastembed import TextEmbedding; list(TextEmbedding(mid).embed(['warm up']))"

# Render injects PORT (default 10000). Shell form is required so the variable
# is expanded at start time. Exactly one worker (NFR-008).
CMD uvicorn mnemos.main:app --host 0.0.0.0 --port "${PORT:-10000}" --workers 1
