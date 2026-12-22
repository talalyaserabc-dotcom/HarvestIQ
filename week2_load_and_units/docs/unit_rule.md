# Unit rule and farmer-code rule (decision log entries, week 2)

## Unit rule
**Standard unit for quantity: kilogram (kg).** Source: BRD requirement R5 and business rule 1.

| Unit found in the files | Rows in all 12 files | Rows loaded (clean table) | Conversion to kg |
|---|---|---|---|
| Kg | 780 | 687 | x 1 |
| Boxes | 615 | 556 | x 24 |
| Crates | 160 | 145 | x 20 |
| **Total** | **1,555** | **1,388** | |

- No row states a different box or crate weight (checked in REMARKS), so the rule applies to every row.
- The clean table shows quantities in kg only (`qty_kg`, `qty_unit` = "kg"). The original QTY and UNIT stay in `raw_pattis`, linked by `row_id`.
- An unknown unit or a non-numeric quantity stops the run, with counts only in the message.
- Public data (market data owner): prices per quintal are divided by 100 to get per kg; arrivals in tonnes (x 1000) or quintals (x 100) are converted to kg.

## Farmer-code rule
The files already carry farmer codes (F followed by four digits, for example F0123): 90 distinct member codes.

- MOBILE and VILLAGE are dropped for every row when the files are loaded, and PARTY_NAME is blanked on farmer rows. Agent names are business names and are kept.
- **Five receipt rows (4 Purchase, 1 Collection) have no member code in the file.** They carry the placeholder `F-UNK`. The placeholder is **not a member identity**: these rows are unresolved, cannot be linked to any member, and are listed by row id in `logs/unit_log.md` and in the data quality note. They are not counted as a member in `dim_member`.
- `dim_member.parquet` holds the 90 member codes only.
- **111 farmer rows = 108 set aside as member receipts + 3 set aside as exact duplicates** (2 Collection, 1 Purchase) of receipts already counted. The classification order sets exact duplicates aside before member receipts, so the 3 repeated rows carry the reason `exact_duplicate`, not `member_receipt`.
- No farmer code appears in the clean sales table, because member receipts are set aside from sales (decision D5).
- 17 farmer names appear under more than one code. Codes are not merged; this goes in the data quality note.
- **The sale-to-member link (TXN_NO to member code) is not established by this step.** Sales rows carry agent codes, not member codes. That mapping is a separate task (decision log D19, O7).
- Logs and run reports hold counts and row ids only. `scripts/pii_scan.py` searches outputs, logs and the repository for phone numbers, farmer names and villages and fails the run if it finds any.

## Order of the week 2 flow
Load and reconcile (ingest) -> row labels (loaded or set aside, with reason) -> column checks -> units and codes (make_clean) -> scan.
Personal data is removed at the first step, so no later step or log can contain it.
