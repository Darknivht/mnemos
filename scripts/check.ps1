# Run every quality check: backend lint/format/types/tests, frontend lint/format/types/tests/build.
# Mirrors .github/workflows/ci.yml. Exit code is non-zero if any check fails.
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$failed = $false

function Invoke-Check {
    param([string]$Name, [scriptblock]$Block)
    Write-Host "== $Name =="
    & $Block
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAILED: $Name" -ForegroundColor Red
        $script:failed = $true
    }
}

Push-Location (Join-Path $root "backend")
Invoke-Check "backend ruff lint" { uv run ruff check . }
Invoke-Check "backend ruff format" { uv run ruff format --check . }
Invoke-Check "backend mypy" { uv run mypy }
Invoke-Check "backend pytest" { uv run pytest }
Pop-Location

Push-Location (Join-Path $root "frontend")
Invoke-Check "frontend eslint" { npm run lint }
Invoke-Check "frontend prettier" { npm run format:check }
Invoke-Check "frontend tsc" { npm run typecheck }
Invoke-Check "frontend vitest" { npm run test }
Invoke-Check "frontend build" { npm run build }
Pop-Location

if ($failed) {
    Write-Host "One or more checks FAILED." -ForegroundColor Red
    exit 1
}
Write-Host "All checks passed." -ForegroundColor Green
