# HarvestIQ Week 2: Load, One Unit (kg), Farmer Codes, No Personal Data

**Client:** Kotgarh Hills Apple Growers Society (KHAGS) · **Project:** HarvestIQ Release 1.0 · **Team:** 20

This folder holds the week 2 code and evidence for the task **"Quantities converted to one unit and farmer identifiers replaced by codes, with no personal data in logs"** (owner: Ankita). It runs after the loading step (Tanvi), and it feeds the row labels (Sandhiya) and the column checks (Talal).

## What It Does

1. **Load** (`pipeline/ingest.py`)
   Saves the 12 monthly files untouched in `data/raw` and checks their SHA-256 checksums before and after loading. It counts every file's rows and labels each row `loaded` or `set_aside` with a reason (exact duplicate, test row or member receipt). Personal data is removed at this step. Result: `data/clean/raw_pattis.parquet`.
2. **Units and codes** (`pipeline/make_clean.py`)
   Converts every quantity to **kg** (1 box = 24 kg, 1 crate = 20 kg, 1 kg = 1 kg) and checks that every farmer identifier is a code (F0123, or the placeholder F-UNK for unresolved rows). Result: `data/clean/clean_pattis.parquet` and `data/clean/dim_member.parquet` (codes only).
3. **Personal data scan** (`scripts/pii_scan.py`)
   Searches outputs, logs, docs and code for phone numbers, farmer names and villages. It prints counts only and fails the run if it finds any.

`pipeline/run_all.py` runs the three steps with one command.

## How to Run

Needs Python 3.11 or later. In PowerShell, in this folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install duckdb pandas pytest
python -m pipeline.run_all --zip "C:\path\to\KHAGS_apple_pattis_Dec25_Nov26.zip"
python -m pytest -q
```

Use the path to your own copy of the client zip.

## Expected Result

| Check | Result |
|---|---|
| Rows in files / in raw table | 1,555 / 1,555 |
| Loaded / set aside | 1,388 / 167 (45 duplicates, 14 test rows, 108 member receipts) |
| Difference per month | 0; checksums match |
| Clean table | 1,388 rows, all in kg (2,108,160 kg) |
| Member codes | 90 member codes, codes only. 5 receipt rows have no code and carry the placeholder F-UNK; they are unresolved, not a member |
| Farmer rows | 111 = 108 member receipts + 3 exact duplicates of receipts |
| Personal data scan | No personal data found |
| Tests | 9 passed |

## Folder Contents

```
README.md
Makefile
.gitignore
pipeline/      ingest.py, privacy.py, units.py, make_clean.py, run_all.py
scripts/       pii_scan.py, make_submission.py
tests/         test_ingest.py, test_units_privacy.py
docs/          unit_rule.md, week2_evidence.md, unit_log.md, load_log.md
Screenshots/   01_load_log.png, 02_units_scan_tests.png, 03_unit_log.png
```

Outputs written on each run (counts only): `logs/load_log.md`, `logs/load_log.csv` and `logs/unit_log.md`.

## Rules This Follows

- **Standard unit is kg** (BRD requirement R5, business rule 1). Other units found: Boxes (× 24 kg) and Crates (× 20 kg). See `docs/unit_rule.md`.
- **The clean table shows kg only.** The original QTY and UNIT stay in `raw_pattis`, linked by `row_id`.
- **Farmers appear only as codes** (BRD Annexure A.4). Mobile numbers and villages are dropped and farmer names are blanked when the files are loaded. Agent names are business names and are kept.
- **Raw files are never edited.** Every set-aside row has a reason, and a failed check stops the run with a message that contains counts only.

## Not Committed to Git, Not Submitted

`data/` (raw client files and outputs), `logs/`, `.venv/`, `.pytest_cache/`, `__pycache__/`, the client zip and any file containing names or phone numbers. The `.gitignore` in this folder blocks all of them.

## Not Done Here

The sale-to-member mapping (TXN_NO to member code) requested by the client is a separate task. This step only creates member codes; it does not link any sale to a member (decision log D19, O7).

## Evidence for the Task

| Done when | Evidence |
|---|---|
| One unit name in the clean data, with a documented rule | `qty_unit` = "kg" on all rows; `logs/unit_log.md`, `docs/unit_rule.md`, `Screenshots/03_unit_log.png` |
| No farmer name, phone or address in any log, output or repository file, checked by a search | Step 3 result "no personal data found" in `Screenshots/02_units_scan_tests.png` |
| Farmer identifiers in the clean tables are codes | `data/clean/dim_member.parquet`, `logs/unit_log.md` |

| Screenshot | Shows |
|---|---|
| `Screenshots/01_load_log.png` | Load log: 1,555 rows reconciled for every month, checksums match |
| `Screenshots/02_units_scan_tests.png` | Units converted to kg, farmer codes, personal data scan, 9 tests passed |
| `Screenshots/03_unit_log.png` | Unit and farmer-code log |
