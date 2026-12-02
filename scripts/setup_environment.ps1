<#
 Prepares the Python environment for this project. Run from the project folder in PowerShell:
     powershell -ExecutionPolicy Bypass -File .\scripts\setup_environment.ps1
 It never deletes anything. An existing .venv is reused. It does not start or run any test.
#>
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

Write-Host "1/5 Checking Python..." -ForegroundColor Cyan
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) { throw "Python was not found. Install Python 3.12-3.14 from python.org and tick 'Add to PATH'." }
python --version

Write-Host "2/5 Virtual environment (.venv)..." -ForegroundColor Cyan
if (Test-Path ".\.venv\Scripts\python.exe") {
    Write-Host "Existing .venv found and kept."
} else {
    python -m venv .venv
}
$venvPython = Join-Path (Get-Location) ".venv\Scripts\python.exe"

Write-Host "3/5 Installing packages from requirements.txt..." -ForegroundColor Cyan
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r requirements.txt

Write-Host "4/5 Installing Playwright browsers (about 400 MB the first time)..." -ForegroundColor Cyan
& $venvPython -m playwright install chromium firefox webkit

Write-Host "5/5 Configuration file and external tools..." -ForegroundColor Cyan
if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env"; Write-Host "Created .env from .env.example (edit it if needed)." }
foreach ($tool in "node", "npm", "git", "k6") {
    if (Get-Command $tool -ErrorAction SilentlyContinue) { Write-Host "  found: $tool" }
    else { Write-Host "  MISSING: $tool  (see application\juice_shop_setup.md)" -ForegroundColor Yellow }
}
Write-Host "`nSetup finished. Next: start Juice Shop, then run .\scripts\run_smoke_tests.ps1" -ForegroundColor Green
