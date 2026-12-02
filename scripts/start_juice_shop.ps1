<#
 Starts a LOCAL Juice Shop that you unpacked from the official release ZIP (juice-shop_20.3.0_...).
     powershell -ExecutionPolicy Bypass -File .\scripts\start_juice_shop.ps1 -Dir C:\juice-shop_20.3.0
 Leave this window open while testing. Stop with Ctrl+C. A restart resets the database.
#>
param([Parameter(Mandatory = $true)][string]$Dir)
if (-not (Test-Path (Join-Path $Dir "package.json"))) { throw "No package.json in $Dir. Point -Dir at the unpacked Juice Shop folder." }
Set-Location $Dir
if (-not $env:PORT) { $env:PORT = "3000" }
Write-Host "Starting Juice Shop on http://127.0.0.1:$($env:PORT) (local) ..." -ForegroundColor Cyan
npm start
