<#
 Runs only the smoke tests (a few seconds). Juice Shop must already be running.
     powershell -ExecutionPolicy Bypass -File .\scripts\run_smoke_tests.ps1
#>
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "No .venv found. Run .\scripts\setup_environment.ps1 first." }
$url = if ($env:JUICE_SHOP_URL) { $env:JUICE_SHOP_URL } else { "http://127.0.0.1:3000" }
try { Invoke-WebRequest -UseBasicParsing "$url/rest/admin/application-version" -TimeoutSec 5 | Out-Null }
catch { Write-Host "Juice Shop does not answer at $url. Start it first (application\juice_shop_setup.md)." -ForegroundColor Red; exit 2 }
& $py scripts\run_tests.py smoke
exit $LASTEXITCODE
