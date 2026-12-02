<#
 Runs every suite in a sensible order and then builds the metrics. Takes a while (browser suites).
     powershell -ExecutionPolicy Bypass -File .\scripts\run_all_tests.ps1
     powershell -ExecutionPolicy Bypass -File .\scripts\run_all_tests.ps1 -WithPerformance   (adds a SMALL k6 load test)
 Restart Juice Shop before a full run so that stock levels and data are fresh.
 Stress, soak, spike and volume (k6) are never started automatically; see performance\README.md.
#>
param([switch]$WithPerformance)
$ErrorActionPreference = "Continue"
Set-Location (Join-Path $PSScriptRoot "..")
$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "No .venv found. Run .\scripts\setup_environment.ps1 first." }
$url = if ($env:JUICE_SHOP_URL) { $env:JUICE_SHOP_URL } else { "http://127.0.0.1:3000" }
try { Invoke-WebRequest -UseBasicParsing "$url/rest/admin/application-version" -TimeoutSec 5 | Out-Null }
catch { Write-Host "Juice Shop does not answer at $url. Start it first." -ForegroundColor Red; exit 2 }

& $py scripts\run_tests.py all
if ($WithPerformance) {
    if (Get-Command k6 -ErrorAction SilentlyContinue) { k6 run performance\load\load.js }
    else { Write-Host "k6 is not installed; skipping performance." -ForegroundColor Yellow }
}
& $py scripts\generate_reports.py
Write-Host "`nMetrics: reports\final\metrics.md" -ForegroundColor Green
