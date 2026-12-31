# HarvestIQ Week 3: Client Measures

**Client:** Kotgarh Hills Apple Growers Society (KHAGS)
**Project:** HarvestIQ Release 1.0
**Team:** 20

This task computes the BRD measures, price paid and received against market price, margin and payment delays. Each measure has one SQL file and at least one result table.

## Inputs

| Folder | Contents | From |
|---|---|---|
| `data/clean/` | `clean_pattis.parquet`, `raw_pattis.parquet` | Week 2 |
| `data/raw/` | Raw client CSV files (personal data scan only) | Week 2 |
| `data/market/` | `fact_market_prices.parquet` | Week 3 market data |

## How to run

Needs Python 3.11 or later. In PowerShell, from the folder that holds `measures`, `docs` and `data`:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install duckdb pandas pytest
python -m pytest -q measures/tests
python measures/run_measures.py
```

If the data is elsewhere, pass the paths with `--clean`, `--raw` and `--market`.

## Results

13 tests pass, all 14 result tables are OK and the personal data scan finds 0 matches.

| Measure | BRD ref | SQL file | Result table (rows) |
|---|---|---|---|
| Gross price against market price | R12 | `r12_gross_vs_modal.sql` | `r12_gross_vs_modal` (189), `r12_unmatched` (1153) |
| Payment delay | R13 | `r13_payment_delay.sql` | `r13_payment_delay` (35), `r13_unpaid` (30) |
| Volume by market and week | R14 | `r14_volume.sql` | `r14_volume` (160) |
| Share of each size by variety | R15 | `r15_size_share.sql` | `r15_size_share` (30) |
| Deductions per kg | R16 | `r16_patti_deductions.sql` | `r16_patti_deductions` (1202), `r16_excluded` (186) |
| Net realisation per kg | R17 | `r17_net_realisation.sql` | `r17_net_realisation` (957) |
| Azadpur against Parala | R18 | `r18_azadpur_vs_parala.sql` | `r18_azadpur_vs_parala` (89), `r18_monthly` (240) |
| Price paid against market price | Task | `t1_price_paid.sql` | `t1_price_paid_vs_market` (45) |
| Margin | Task | `t2_margin.sql` | `t2_margin` (86) |
| Net price received against market price | Design | `t3_net_vs_modal.sql` | `t3_net_vs_modal` (148) |

SQL files are in `measures/sql/`. Shared rules are in `00_base.sql`. Result CSV files are written to `data/measures/`.

Full definitions are in section 11 of `docs/Design.md`. Row counts and price coverage are in `docs/measure_row_counts.md`.

## Limitations and open points

- **Price coverage is low.** Gala, Red Gold and Granny Smith have no public price series, and Chandigarh has no assigned public market.
- **"Delicious" and "Royal Delicious"** are separate public price series and are not merged.
- **Freight for Chandigarh and CA store** has no agreed default. Pattis with no written freight are left out of net figures.
- **Price paid and margin** are not defined in the BRD. The team's working definitions need client confirmation.
- **CA store benchmark** uses the mean Azadpur modal price in the sale month. The exact formula is still open.

## Personal data

Do not commit `data/` or `.venv/`. The raw files contain farmer names and phone numbers.
