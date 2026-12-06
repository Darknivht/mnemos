# MNEMOS backend — Hugging Face Spaces (Docker SDK) image.
#
# Free CPU Basic hardware: 2 vCPU / 16 GB RAM / 50 GB disk, no payment card.
# Spaces build from the ROOT of the Space repository and expose ONE port
# (README `app_port`, default 7860), so uvicorn listens directly on 7860:
# no nginx, no reverse proxy (docs/DEPLOYMENT_GUIDE.md, free-tier section).
#
# BUILD CONTEXT: the CONTENTS of backend/, not the directory. Assemble the
# Space repository with scripts/deploy-hf-space.ps1 rather than by hand —
# pyproject.toml and uv.lock must sit next to this file.
#
# Why not backend/Dockerfile: it listens on 8000 and relies on the nginx
# reverse proxy in docker-compose, which a single-port Space cannot run.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    # ONNX embedding weights live in an app-owned cache, readable by the runtime user.
    HF_HOME=/opt/hf-cache \
    FASTEMBED_CACHE_PATH=/opt/hf-cache/fastembed \
    PORT=7860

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

# Pre-download the ONNX embedding weights at build time (ADR-011/ADR-016). The
# model id is imported from the application, so the constant keeps one source
# of truth. A cold start then costs a model load, not a ~90 MB download.
RUN python -c "from mnemos.integrations.embeddings import EMBEDDING_MODEL_ID as mid; from fastembed import TextEmbedding; list(TextEmbedding(mid).embed(['warm up']))"

EXPOSE 7860

# Spaces marks the Space as crashed when this probe keeps failing.
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:7860/health', timeout=4).status==200 else 1)"

# Production start: exactly one worker (NFR-008). Each extra worker loads its
# own copy of torch, which is the fastest way to exhaust a small container.
CMD ["uvicorn", "mnemos.main:app", "--host", "0.0.0.0", "--port", "7860", "--workers", "1"]
