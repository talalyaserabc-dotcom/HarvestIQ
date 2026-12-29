# Week 3 | Clean tables: build and verification

**Scope:** SQL tables in DuckDB, one place for each named measure, and one repeatable build command.
This is the clean-table review, not approval of the dashboard or final client comparisons.

## Reproduce from the repository root

Use the project environment with DuckDB and the private and team Parquet inputs
listed in WEEK3_BUILD.md. Do not commit the inputs or the generated database.

```sh
python test_week3_prices.py
python build_week3.py
```

The second command runs the entire build. With GNU Make, `make build` calls
the same runner. The reported Windows run used Python 3.11.9 and DuckDB 2.0.1
with the project packages added to the Python import path because the local
virtual-environment executable was inaccessible. GNU Make was not tested on Windows.

## Acceptance checks

- **Documented SQL:** The runner checked the opening comment of each of the nine files
  (01 through 09) and executed them in sequence. The first SELECT reads the raw
  input; the runner materializes it as the staging table.
- **Unique metric definitions:** The runner searched the project sql directory after
  masking comments and strings. It found the definitions below and would stop on
  a missing or duplicate alias. The search checks names, not synonymous formulas.
- **Successful build:** The reported run reached `Week 3 review build passed` after
  reconciling transaction IDs, eligible count, kg and billed amount. The pricing
  test ran twice on fixtures, not two complete runs of the real build.

| Measure | Definition in this snapshot | Count |
|---|---|---:|
| `days_to_payment` | `sql/04_payment_delay.sql:5` | 1 |
| `rate_per_kg` | `sql/06_rate_review.sql:26` | 1 |
| `gross_per_kg` | `sql/07_daily_gross.sql:9` | 1 |
| `gross_gap_vs_modal` | `sql/09_daily_comparison.sql:17` | 1 |

Independent search from the repository root, including new SQL files before staging:

```sh
git grep --untracked -niE "AS[[:space:]]+(days_to_payment|rate_per_kg|gross_per_kg|gross_gap_vs_modal)([^[:alnum:]_]|$)" -- sql
```

## Snapshot reconciliation

| Check | Observed result |
|---|---|
| Source transactions | 1,555 = 1,388 loaded + 167 set aside |
| Applied corrections | 1,922 events affecting 1,202 IDs; all 1,388 sales retained once |
| Transaction dates | 1,388 parsed; none missing or invalid |
| Payment delays | 1,269 valid; 100 missing and 19 before sale produce NULL, not zero |
| Written rate basis | 789 kg + 428 box + 130 quintal = 1,347 eligible; 41 unplaced |
| Independent payment eligibility | 38 of the 41 held out of pricing still have a valid payment delay |
| Daily comparison grain | 1,291 groups: day, market, variety, client size |
| Public quotes | 1,049 nonblank grades; one distinct public label; no overlap with client size codes |

### Daily price coverage

| Status | Daily groups | Eligible sales |
|---|---:|---:|
| Candidate | 141 | 145 |
| No same-key quote | 944 | 987 |
| Storage pending | 206 | 215 |
| **Total** | **1,291** | **1,347** |

The 147 matches in the initial day/market/variety check cover **all** loaded
rows. The 145 candidate sales above are **after** the pricing checks. These
figures use different populations. No size-equivalent matches were demonstrated.

## Decisions requested before publishing price conclusions

1. Confirm the provisional INR 0.05/kg reconciliation tolerance against D1/D2.
   The 41 exceptions remain in the private rate_review table; they were not deleted.
2. Confirm whether a single same-day public quote for market and variety may be
   compared across client sizes. The public grade is not a client size code.
   Until approval, signed gross gaps are candidates only, not net comparisons.
3. Keep unmatched gaps NULL. The storage comparison requires a separate monthly
   decision and is not populated by this daily build.
