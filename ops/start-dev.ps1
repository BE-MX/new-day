param(
  [string]$HostAddress = "127.0.0.1",
  [int]$ApiPort = 8000,
  [int]$WebPort = 5173
)

$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$apiDir = Join-Path $root "apps\api"
$webDir = Join-Path $root "apps\web-prototype"

if (-not $env:NEWDAY_OWNER_PASSWORD) {
  $env:NEWDAY_OWNER_PASSWORD = "newday-local"
}
if (-not $env:NEWDAY_SECRET_KEY) {
  $env:NEWDAY_SECRET_KEY = "newday-local-dev-secret"
}
if (-not $env:NEWDAY_AGENT_TOKEN) {
  $env:NEWDAY_AGENT_TOKEN = "newday-local-agent-token"
}
if (-not $env:NEWDAY_HOME) {
  $env:NEWDAY_HOME = Join-Path $apiDir "data\newday"
}
$env:VITE_API_BASE_URL = "http://$HostAddress`:$ApiPort/api/v1"

if (-not (Test-Path (Join-Path $apiDir ".venv\Scripts\python.exe"))) {
  Push-Location $apiDir
  python -m venv .venv
  .\.venv\Scripts\python -m pip install -r requirements.txt
  Pop-Location
}

if (-not (Test-Path (Join-Path $webDir "node_modules"))) {
  Push-Location $webDir
  npm install
  Pop-Location
}

$apiOut = Join-Path $apiDir "api-server.log"
$apiErr = Join-Path $apiDir "api-server.err.log"
$webOut = Join-Path $webDir "dev-server.log"
$webErr = Join-Path $webDir "dev-server.err.log"

Start-Process -FilePath (Join-Path $apiDir ".venv\Scripts\python.exe") `
  -ArgumentList "-m","uvicorn","app.main:app","--host",$HostAddress,"--port",$ApiPort `
  -WorkingDirectory $apiDir `
  -WindowStyle Hidden `
  -RedirectStandardOutput $apiOut `
  -RedirectStandardError $apiErr

Start-Process -FilePath "npm.cmd" `
  -ArgumentList "run","dev","--","--host",$HostAddress,"--port",$WebPort `
  -WorkingDirectory $webDir `
  -WindowStyle Hidden `
  -RedirectStandardOutput $webOut `
  -RedirectStandardError $webErr

Write-Host "NewDay API: http://$HostAddress`:$ApiPort"
Write-Host "NewDay Web: http://$HostAddress`:$WebPort"
Write-Host "Default local login: owner / newday-local"
Write-Host "Default local agent token: newday-local-agent-token"
