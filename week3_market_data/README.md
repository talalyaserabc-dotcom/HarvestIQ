# HarvestIQ Week 3: Public Market Data (Agmarknet, apple)
 
> **Source actually used:** Agmarknet portal (agmarknet.gov.in), Daily Price and Arrival reports, downloaded 2026-12-25 for December 2025 to November 2026. CEDA's data ended on 30/10/2025, so it was not used. Credit Agmarknet (Directorate of Marketing & Inspection) in the dashboard and report.
 
**Client:** Kotgarh Hills Apple Growers Society (KHAGS) · **Project:** HarvestIQ Release 1.0 · **Team:** 20
 
Code and evidence for the task **"Agmarknet daily prices and arrivals downloaded for the client's markets and commodity over the same twelve months"**.
 
## What it does
 
1. **You download** the apple price and arrival files from Agmarknet sources (steps in `docs/market_data_howto.md`).
2. **`market.register`** keeps each download unchanged in `data/market_raw/`, with the download date in its name, and records its checksum, source, link and steps in `docs/market_data_sources.csv`.
3. **`market.build`** checks the downloads and writes `data/market/fact_market_prices.parquet`, `fact_market_arrivals.parquet` and `missing_days.csv`, plus the readable log `docs/market_data_log.md`.
 
The checks: the date range starts and ends in the same months as the transaction files; all twelve months have prices and arrivals; each client market has data; prices are positive with min ≤ modal ≤ max; one price per market, variety, grade and day; prices look like Rs per quintal; raw files are unchanged. A failed check stops the run with a clear message.
 
## Results
 
Build on 2026-12-25: **all checks passed**; 9 tests passed.
 
- 1,049 price rows and 472 arrival rows, December 2025 to November 2026.
- The period is the build's default (December 2025 to November 2026); no transaction file was present to read it from.
 
| Market | Days with data (price and arrivals) | Days without |
|---|---|---|
| Azadpur | 287 | 78 |
| Bhattakufar | 85 (June to October 2026 only) | 280 |
| Parala | 100 (June to October 2026 only) | 265 |
 
## Run it
 
Needs Python 3.11 or later. In PowerShell, in this folder:
 
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install duckdb pandas pytest
python -m pytest -q
python -m market.register --file "C:\path\to\Daily Price Report.csv" --source "Agmarknet portal" --kind price --url https://agmarknet.gov.in
python -m market.register --file "C:\path\to\Daily Arrival Report.csv" --source "Agmarknet portal" --kind arrival --url https://agmarknet.gov.in
python -m market.build
notepad docs\market_data_log.md
```
 
## Folder contents
 
```
README.md  .gitignore
market/        common.py, register.py, build.py
config/        market_name_mapping.csv
docs/          market_data_howto.md, week3_evidence.md, market_data_sources.csv, market_data_log.md
tests/         test_market.py
scripts/       make_submission.py
Screenshots/   evidence for the task
```
 
## Rules this follows
 
- Public data is never edited by hand. Raw files are kept exactly as downloaded.
- One main source for the year; others only fill gaps or check. The source of every row is kept.
- Prices are in Rs per quintal; the build adds Rs per kg (÷ 100). Arrivals are converted to quintals and kg.
- Days with no data are listed, never filled silently.
- Markets: Azadpur (Delhi), Parala, Bhattakufar (the BRD's "Shimla (Bhattakufar)"). The Agmarknet market called "Shimla" is a different market and is not used unless the client confirms.
 
## Not committed to Git
 
`data/` (raw downloads and tables), `.venv/`, caches. The download record `docs/market_data_sources.csv` and the log are committed. To create a clean submission zip: `python scripts/make_submission.py`.
 
## Not done here
 
Chandigarh has no public market assigned yet (BRD open point 1, decision log O2). Matching variety names and sizes to our varieties comes in the clean tables step.
 