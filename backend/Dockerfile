# MNEMOS backend — production image.
# Multi-stage: install locked deps, then run uvicorn (no dev server).
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# uv for locked, reproducible installs.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml uv.lock ./
COPY src ./src

# Install the project + locked runtime deps (no dev group).
RUN uv sync --frozen --no-dev --no-editable

ENV PATH="/app/.venv/bin:$PATH"

# Non-root runtime user.
RUN useradd --create-home --uid 10001 mnemos
USER mnemos

EXPOSE 8000

# Healthcheck hits the liveness endpoint.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status==200 else 1)"

# Production start: uvicorn, no --reload. APP_ENV=production disables /docs.
CMD ["uvicorn", "mnemos.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
