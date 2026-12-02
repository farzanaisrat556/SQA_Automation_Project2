# Installing and starting Juice Shop locally (Windows)

Tests target **v20.3.0** (commit `f189f521266f42c6bd05884468292000cee852ed`, tag `v20.3.0`). Other versions may
change page layout and rules; `TC-DEP-001` tells you when the version differs. Repository:
https://github.com/juice-shop/juice-shop · Releases: https://github.com/juice-shop/juice-shop/releases

Juice Shop is **not** included in this project. Use a **local** instance; never test a public one.

## Option A. Prebuilt release (simplest)

1. Install Node.js 22 or 24 LTS from https://nodejs.org (the release asset for Node 22 is named
   `juice-shop-20.3.0_node22_win32_x64.zip`; pick the asset matching your Node major version and Windows x64).
2. Download that ZIP from the v20.3.0 release page and unpack it, for example to `C:\juice-shop_20.3.0`.
3. Start it (PowerShell, project folder):
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\start_juice_shop.ps1 -Dir C:\juice-shop_20.3.0
   ```
   or manually: `cd C:\juice-shop_20.3.0; npm start`. Keep the window open.
4. Check: open http://127.0.0.1:3000 in a browser, or `Invoke-WebRequest http://127.0.0.1:3000/rest/admin/application-version`
   should return `{"version":"20.3.0"}`.
5. Stop with `Ctrl+C`. A restart **resets the database** (fresh stock, no test accounts).
6. For the database tests set `JUICE_SHOP_DIR=C:\juice-shop_20.3.0` in `.env` (the tests read `data\juiceshop.sqlite` read-only).

## Option B. Docker

```powershell
docker run --rm -p 127.0.0.1:3000:3000 bkimminich/juice-shop:v20.3.0
```
Binding to `127.0.0.1` keeps the instance private. Database tests (`tests\database`) need file access, so they report BLOCKED with Docker.

## Source checkout for unit tests (needed only for `tests\unit\juice_shop` and the mutation check)

The unit tests call real TypeScript functions, so they need the source code (separate from the running shop):

```powershell
cd C:\
git clone --depth 1 --branch v20.3.0 https://github.com/juice-shop/juice-shop.git juice-shop-src
cd juice-shop-src
npm install --ignore-scripts
npm rebuild sqlite3
```
Then set `JUICE_SHOP_SOURCE_DIR=C:\juice-shop-src` in `.env`. `scripts\run_unit_tests.py` copies the test files into
`test\sqa` of that checkout, runs them, and removes the copy. No application file is changed. If `npm rebuild sqlite3`
fails, install the Visual Studio Build Tools (C++ workload) or use Node 22 LTS, which has prebuilt binaries.
Verify the version: `git -C C:\juice-shop-src describe --tags` prints `v20.3.0`.

## Installing k6

```powershell
winget install k6 --source winget
```
or the MSI from https://dl.k6.io/msi/k6-latest-amd64.msi (docs: https://grafana.com/docs/k6/latest/set-up/install-k6/).
Check with `k6 version`.

## Troubleshooting

| Symptom | Likely cause and action |
|---|---|
| Port 3000 busy | Another program uses it. Close it or start Juice Shop with `$env:PORT=3001` and set `JUICE_SHOP_URL=http://127.0.0.1:3001` in `.env`. |
| Tests report BLOCKED "not reachable" | Juice Shop is not started or the URL in `.env` is wrong. |
| Many tests BLOCKED "no product is ..." | Stock was used up by earlier runs. Restart Juice Shop. |
