# HarvestIQ Week 2: Row Labels (loaded, loaded with correction, set aside)
 
**Client:** Kotgarh Hills Apple Growers Society (KHAGS) · **Project:** HarvestIQ Release 1.0 · **Team:** 20
 
This folder holds the code and evidence for the task **"Every row labelled loaded, loaded with stated correction, or set aside with a written reason"** (owner: Sandhiya). It runs on the output of the loading step and feeds the column checks.
 
## What It Does
 
1. **Load** (`pipeline/ingest.py`): saves the 12 monthly files untouched in `data/raw`, checks SHA-256 checksums before and after, counts every file's rows, and removes personal data. Result: `data/clean/raw_pattis.parquet`.
2. **Row labels** (`pipeline/label_rows.py`):
   - Adds a `status` column that starts blank for every row (blank count = total rows).
   - Sets aside rows that cannot be used, each with a written reason in `set_aside.parquet`.
   - Corrects values with stated rules, each change listed in `corrections.parquet`.
   - Counts rows per status with `sql/status_counts.sql` and checks the three labels add up to the total, with no blanks.
3. **Personal data scan** (`scripts/pii_scan.py`): fails the run if it finds a phone number, farmer name or village.
 
## How to Run
 
Needs Python 3.11 or later. In PowerShell, in this folder:
 
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install duckdb pandas pytest
python -m pipeline.run_labels --zip "C:\path\to\KHAGS_apple_pattis_Dec25_Nov26.zip"
python -m pytest -q
notepad logs\status_log.md
```
 
## Expected Result
 
| Check | Result |
|---|---|
| Rows in files / raw table | 1,555 / 1,555 (difference 0, checksums match) |
| Before labelling | (blank) 1,555 |
| After labelling | loaded 186, loaded_with_correction 1,202, set_aside 167 = 1,555; blank 0 |
| Set-aside reasons | exact_duplicate 45, test_row 14, member_receipt 108, unreadable_date 0 |
| Corrections | 1,922 changes on 1,202 rows (market, size, variety names) |
| Personal data scan | No personal data found |
| Tests | 10 passed |
 
## Folder Contents
 
```
README.md  Makefile  .gitignore
pipeline/      ingest.py, label_rows.py, privacy.py, run_labels.py
sql/           status_counts.sql
scripts/       pii_scan.py, make_submission.py
tests/         test_ingest.py, test_labels.py, test_pii_scan.py
docs/          row_labels.md, week2_row_labels_evidence.md
```
 
Outputs on each run: `data/clean/raw_pattis.parquet`, `set_aside.parquet`, `corrections.parquet`, and `logs/status_log.md` (counts only).
 
## Rules This Follows
 
- **Exactly one label per row.** A row is set aside before it can be corrected. Raw values are never changed.
- **Set-aside order:** exact duplicate, then test row, then member receipt, then unreadable date. Each has written reason text and a decision log rule (D5, D6, BRD R3).
- **Corrections** are market names (D8), size grades (D7 and a size mapping) and variety names (assumption A6). Dates in four formats are parsed, not corrected (assumption A13).
- A failed check stops the run with a message that contains counts only.
 
## Not Committed to Git, Not Submitted
 
`data/`, `logs/`, `.venv/`, `.pytest_cache/`, `__pycache__/`, the client zip and any file with names or phone numbers (blocked by `.gitignore`). To create a clean submission zip, run `python scripts/make_submission.py`. Do not zip the whole folder by hand.
 
## Evidence for the Task
 
See `docs/week2_row_labels_evidence.md`. The counts for each run are written to `logs\status_log.md`.
 