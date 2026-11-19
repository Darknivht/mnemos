# Start the backend dev server (http://127.0.0.1:8000, docs at /docs).
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Push-Location (Join-Path $root "backend")
uv run uvicorn mnemos.main:app --reload --host 127.0.0.1 --port 8000
Pop-Location
