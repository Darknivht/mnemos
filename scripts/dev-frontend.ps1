# Start the frontend dev server (http://localhost:5173, proxies /api to the backend).
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Push-Location (Join-Path $root "frontend")
npm run dev
Pop-Location
