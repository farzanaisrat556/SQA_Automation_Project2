# Dataset: UCI Online Retail

| Item | Value |
|---|---|
| Source page | https://archive.ics.uci.edu/dataset/352/online+retail |
| Download | https://archive.ics.uci.edu/static/public/352/online+retail.zip |
| Licence | CC BY 4.0 (attribution required) |
| DOI | 10.24432/C5BW33 |
| Citation | Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33 |
| Published size | 541,909 rows, 8 columns (InvoiceNo, StockCode, Description, Quantity, InvoiceDate, UnitPrice, CustomerID, Country) |

## Folders

- `raw/` the untouched download (`Online Retail.xlsx`) with `checksum.json` (SHA-256). **Never edited.**
- `processed/` a cleaned **copy** (`online_retail_clean.csv`), the rejected rows with reasons
  (`online_retail_rejected.csv`) and `testdata.json` (derived valid / invalid / boundary values).
- `analysis/` `quality_report.json`, `.md`, `.xlsx`: what the real file contains.

Create everything with `python scripts\prepare_dataset.py all` (steps: `download`, `analyze`, `clean`, `testdata`).
The files in `raw`, `processed` and `analysis` are not shipped: they appear only after you run it, so no number in this
project is claimed about the data before it was analysed. See `documentation/DatasetDocumentation.md` for rules and mapping.
