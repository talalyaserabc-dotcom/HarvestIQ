# Week 2 column validation

The existing ingest pipeline reads each file as text. Before concatenation, validate its headers. After assigning the existing classification reasons, validate all original columns before stripping personal data. Run on every ingestion, not on the final cleaned subset alone.

| Column | Check |
|---|---|
| TXN_NO | Required; no uniqueness constraint on transaction number |
| TXN_DATE | Parseable within release dates |
| TYPE | Known transaction type |
| PARTY_CODE | Optional alphanumeric code; missing receipt code flagged |
| PARTY_NAME | Required; test detection uses existing ingest classification |
| MOBILE | Optional ten-digit format; no values logged |
| VILLAGE | Optional text without control characters |
| VARIETY | Known raw aliases (A6 remains provisional) |
| GRADE | Known raw aliases |
| QTY | Finite positive numeric |
| UNIT | Kg, Boxes, Crates |
| RATE | Finite positive numeric |
| AMOUNT | Finite positive numeric; candidate rate-basis comparison |
| MARKET | Valid sale market or receipt location |
| PAY_DATE | Optional parseable date; before dispatch flagged |
| REMARKS | Optional text without control characters |
| FREIGHT | Optional nonnegative number or per-box/per-kg format |
| COMMISSION | Optional percentage from 0 through 100 |

Mandatory rule failures stop with a sanitized message. Warnings are deliberately not silently corrected: earlier payment dates and unresolved receipt codes are logged; unmatched amounts are flagged for the later price-measure exclusion rule (D2). The 0.5% relative amount-matching tolerance is a proposed diagnostic setting and requires team confirmation; it must not replace the final approved accounting logic.

Reports stay local: validation_summary.csv (checks by file and column), validation_issues.csv (source filename, 1-based data-row number, column, rule, severity), flagged_rows.csv (source filename, 1-based data-row number, reason). A data-row number excludes the header. No names, phone numbers, villages, raw values or full row payloads are exported. The existing ingestion classification is the only authority for duplicate, test and receipt reason precedence.

Integration: in pipeline/ingest.py import validate_headers and validate_rows from pipeline.validate. Call validate_headers(df, name) just after reading each CSV and before adding metadata. Call validate_rows(all_rows, log_dir) directly after all_rows["_reason"] = classify(all_rows), before strip_personal.

Run synthetic tests from week2_load_and_units: python -m unittest discover -s tests -p test_validation.py
