# Dataset documentation: UCI Online Retail

## 1. Provenance and licence
- Source: https://archive.ics.uci.edu/dataset/352/online+retail (official UCI Machine Learning Repository page).
- Download used by the project: https://archive.ics.uci.edu/static/public/352/online+retail.zip, fetched by
  `scripts/prepare_dataset.py download`. The SHA-256 checksum, URL and download time are saved in `dataset/raw/checksum.json`.
- Licence: **Creative Commons Attribution 4.0 (CC BY 4.0)**. Reuse is allowed with attribution.
- Citation: Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33.
- Published description: transactions of a UK online retailer, 01/12/2010–09/12/2011, 541,909 instances, 8 attributes.
  These are the *published* figures; the analysis step compares them with the real file (`TC-DQ-002`).

## 2. Columns
| Column | Meaning (published) |
|---|---|
| InvoiceNo | 6-digit invoice number; a leading `C` marks a cancellation |
| StockCode | 5-digit product code (some codes have letters or are special codes such as POST) |
| Description | Product name |
| Quantity | Units per line (negative for returns/cancellations) |
| InvoiceDate | Date and time of the invoice |
| UnitPrice | Price per unit in pounds sterling |
| CustomerID | 5-digit customer number |
| Country | Customer country |

## 3. Analysis
`python scripts/prepare_dataset.py analyze` reads the real file and writes `dataset/analysis/quality_report.json/.md/.xlsx`:
row and column counts, missing values per column, duplicates, cancellations, non-positive quantities and prices,
unusual stock codes, outliers (Tukey fences with k = 3), country distribution. The author of this package could not
download the file (network restrictions), so **no statistic about the data is stated in this project before you run it**.

## 4. Cleaning (on a copy; the original is never changed)
Rows are **rejected** (kept in `online_retail_rejected.csv` with the reason) for: unparseable numbers, unparseable dates,
exact duplicates, missing description, cancellation invoices (`C...`), quantity ≤ 0, unit price ≤ 0.
Rows are only **flagged** (kept): missing CustomerID, non-standard stock code, extreme quantity or price, country
"Unspecified". Every input row lands in exactly one output (`cleaned + rejected = input`, checked by `TC-FWK-`/`TC-DQ-` tests).
Cleaned rows get trimmed text, typed columns and `LineTotal = Quantity × UnitPrice`.

## 5. Derived test data (`dataset/processed/testdata.json`, seed 352, deterministic)
| Set | Content | Used for |
|---|---|---|
| valid records | genuine cleaned rows | feedback comments, search terms (TC-BAT-001, 005) |
| invalid records | sample per reject rule (negative quantity, zero price, missing description, cancellation, duplicate…) | documented invalid examples; data-quality tests |
| boundary | shortest/longest descriptions, min/median/p95/max quantity | quantity shapes in TC-BAT-003; the longest and shortest descriptions are available for manual length checks |
| edge | descriptions with special characters (`& ' " + / % # < >`) | TC-BAT-006 |
| invoices | 10 invoices with 2–5 distinct products | basket batch shape (TC-BAT-003) |
| countries | distinct countries | address batch (TC-BAT-002) |
| subsets / volume | `BATCH_SIZE` (default 25, max 200) records; k6 volume test uses `RECORDS` | batch and volume runs |

## 6. Honest mapping to Juice Shop
Juice Shop has **no import for this dataset** and its products (juices, merchandise) differ from the retailer's
products (gifts, home goods). The dataset is therefore *not* loaded into Juice Shop. Mapping used:
| Dataset field | Juice Shop use | Why it is legitimate |
|---|---|---|
| Description | search terms, feedback comments | free text of realistic length/characters |
| Country | address country | plain text field |
| Quantity | shape of basket quantities | numeric boundaries; capped to real stock |
| InvoiceNo grouping | number of lines per basket | multi-line basket structure only |
| CustomerID, InvoiceDate, StockCode, UnitPrice | **not mapped** | no matching feature; forcing it would be artificial |

## 7. Limitations
The data is from 2010–2011, one UK retailer, not from Juice Shop. It supports *data-quality* testing of the dataset itself and
realistic *input values*; it cannot show how Juice Shop behaves with a real retailer's catalogue.
