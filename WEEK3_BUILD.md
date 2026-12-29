# Week 3 | Clean tables and daily price review

Run from the repository root: `python build_week3.py` or `make build` if GNU Make is installed.
Requires the existing stage package including Makefile and SQL 01-05, Python 3.11+
and DuckDB. Build output is private, outside Git. Never add data, logs or DuckDB
files to the public repository. No row values are needed for a review.

## Pipeline and reconciliation

1. SQL 01 keeps all 1,555 raw classifications. SQL 02 groups verified field
   edits by row ID before joining 1,388 loaded rows. It preserves original
   market, variety and grade. The 167 set-aside rows stay in the staging table.
2. SQL 03 parses ISO, day-month-year, day/month/yy and day-Mon-yy; no invented
   dates. SQL 04 counts elapsed calendar days including valid zero days.
   Blank, invalid and pre-sale payment dates yield NULL and retain their flags.
3. SQL 05 counts possible keys without attaching prices to sales.
4. SQL 06 checks the written rate as rupees per kg, 24-kg box or 100-kg quintal,
   using the already converted kg and billed amount to choose one basis.
   The provisional tolerance in review_tolerance() is INR 0.05/kg, not a signed-off
   client rule. Review it against team decisions D1/D2 before release. There is no
   forced target for exclusions. Invalid, unplaced or ambiguous rates are retained
   in rate_review but never used in daily price measures. They remain eligible for
   the independent delay calculation if their payment dates are valid.
5. SQL 07 uses the ratio of total billed amount to total kg, not a mean of
   individual prices. The grain is sale day, corrected market, variety and size.
6. SQL 08 keeps one record per exact normalized day, project market and variety.
   SQL 09 compares each size to a unique positive market quote only as a
   review candidate. Market grade and client size are distinct fields; no
   assertion of size equivalence is made. A positive signed gap means gross
   sales per kg exceeded the day's public quote. No borrowing a different
   variety, day or market. No arbitrary choice among multiple quotes.
   Chandigarh remains unmatched if no quote. CA storage is left pending
   for the separate monthly rule. Do not interpret these gaps as net prices.
   Do not aggregate daily rows by a simple average, sum repeated market
   quotes or treat missing quotes as zero.

## Acceptance evidence

Each SQL file starts with its purpose. One build runs all nine files inside
one transaction and stops on a failed integrity check. Row counts, IDs, kg and
gross reconciliation and aggregate coverage are printed. The build reports
SQL alias definitions with paths and line numbers and rejects missing or
repeated aliases. Supplement the alias check with manual review for differently
named copies of the same formula. After staging, run:
`git grep -niE "AS (days_to_payment|rate_per_kg|gross_per_kg|gross_gap_vs_modal)" -- sql`

The search should have exactly four definitions (04, 06, 07, 09).
Rerun the build and compare counts; do not publish a database or row examples.
Run the optional no-input test with `python test_week3_prices.py`.
Review tolerance, category coverage and size/grade policy with the team before
publishing. This is the clean-table and daily gross comparison layer, not
net profit, a storage benchmark or weekly net comparisons.
