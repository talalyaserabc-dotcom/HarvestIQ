# Week 2 Task Evidence: Quantities in One Unit, Farmer Codes, No Personal Data in Logs

Task: Quantities converted to one unit and farmer identifiers replaced by codes, with no personal data in logs.

Run (from the project folder, with .venv active):

    python -m pipeline.run_all --zip "C:\path\to\KHAGS_apple_pattis_Dec25_Nov26.zip"
    python -m pytest -q
    python scripts/make_submission.py

Result: 1,555 rows loaded and reconciled (1,388 loaded, 167 set aside, difference 0); 1,388 clean rows in kg; 90 member codes; no personal data found; 13 tests passed.

| Done when | Evidence | Where |
|---|---|---|
| All quantity columns show one unit name, and the conversion is a documented rule | `qty_unit` = "kg" on all 1,388 clean rows. Kg x 1, Boxes x 24, Crates x 20. The original QTY and UNIT stay in `raw_pattis` (same `row_id`) | `logs/unit_log.md`, `docs/unit_rule.md`, `Screenshots/03_unit_log.png` |
| No farmer name, phone or address in any log, output or repository file, checked by a search | Scan of outputs, logs, docs and code: "no personal data found" | STEP 3/3 output, `Screenshots/02_units_scan_tests.png` |
| Farmer identifiers in the clean tables are codes such as F001 | 90 member codes in the form F0123 (members table, codes only) | `data/clean/dim_member.parquet`, `logs/unit_log.md` |
| Start here: unit written at the top of the design document, other units listed | "Standard unit: kg (BRD R5). Other units: Boxes (x 24), Crates (x 20)" | `docs/Design.md`, top of the file |

## Points explained

- **F-UNK:** 5 receipt rows (4 Purchase, 1 Collection) have no member code in the file. They carry the placeholder F-UNK, which is not a member identity. They are unresolved, cannot be linked to any member, are not counted in the 90 codes, and their row ids are in `logs/unit_log.md`.
- **111 farmer rows against 108 member receipts:** 111 = 108 set aside as member receipts + 3 set aside as exact duplicates of receipts (2 Collection, 1 Purchase). Duplicates are set aside first, so those 3 carry the reason `exact_duplicate`.
- **No farmer code in the clean sales table:** member receipts are set aside from sales (decision D5), so the codes are in `dim_member` and `raw_pattis`.
- **Protecting the data:** raw client files, `data/`, `logs/`, `.venv`, `.pytest_cache` and `__pycache__` are blocked by `.gitignore`. The submission zip is built with `scripts/make_submission.py` (code, docs and screenshots only).

## Not claimed as done

The sale-to-member mapping (TXN_NO to member code) requested by the client. It is a separate task (decision log D19, O7). This step only creates member codes.

## Screenshots (Screenshots/)

- `01_load_log.png`: load log, 1,555 rows reconciled, checksums match
- `02_units_scan_tests.png`: units converted to kg, farmer codes, personal data scan, 13 tests passed
- `03_unit_log.png`: unit and farmer-code log
- `04_clean_zip.png`: clean submission zip created, no data or .venv included