Week2 row labels evidence
 · MD
# Evidence: every row labelled loaded, loaded with stated correction, or set aside with a written reason
 
Run: python -m pipeline.run_labels --zip "KHAGS_apple_pattis_Dec25_Nov26.zip"   (Step 2/3)
Test: python -m pytest -q   (10 passed)
 
| Done when | Evidence | Where |
|---|---|---|
| Every row in the raw table has exactly one label | `status` has only loaded (186), loaded_with_correction (1,202) or set_aside (167); blank = 0; row ids unique | `logs/status_log.md`, `data/clean/raw_pattis.parquet` |
| Every set-aside row has a written reason text in the set-aside table | 167 rows in `set_aside.parquet`, each with reason code, written reason text and rule | `data/clean/set_aside.parquet`, `docs/row_labels.md` |
| A count query shows the three labels add up to the total row count with no gaps | Before: (blank) 1,555. After: 186 + 1,202 + 167 = 1,555 | `sql/status_counts.sql`, Step 2/3 output |
| Start here: status column with a blank default; count query starting with the blank count | Blank count = total rows before labelling; first line of every result is the blank count | `sql/status_counts.sql`, `logs/status_log.md` |
 
## Run results
 
| Check | Result |
|---|---|
| Rows in files / raw table | 1,555 / 1,555 (difference 0) |
| Checksums | match for all 12 months |
| Before labelling | (blank) 1,555 |
| After labelling | loaded 186, loaded_with_correction 1,202, set_aside 167; blank 0 |
| Set-aside reasons | exact_duplicate 45, member_receipt 108, test_row 14 |
| Corrections | 1,922 changes on 1,202 rows |
| Personal data scan | 19 files scanned, no personal data found |
| Tests | 10 passed |
 