# Install/sync all development dependencies (backend + frontend).
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent

Write-Host "== Backend: uv sync =="
Push-Location (Join-Path $root "backend")
uv sync
Pop-Location

Write-Host "== Frontend: npm ci =="
Push-Location (Join-Path $root "frontend")
npm ci --no-audit --no-fund
Pop-Location

Write-Host "Done. Copy .env.example to .env and frontend/.env.example to frontend/.env.local if not done yet."
