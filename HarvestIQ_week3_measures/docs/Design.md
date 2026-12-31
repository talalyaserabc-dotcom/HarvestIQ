# Design Document: KHAGS Apple Sales Realisation Analytics
 
**Project:** HarvestIQ, Release 1.0
**Client:** Kotgarh Hills Apple Growers Society (KHAGS)
**Prepared by:** Team 20, LogicVeda Technologies
**Version:** 1.3, 30 December 2026
 
**Standard unit for quantity:** kg (BRD requirement R5). Other units found in the files: Boxes (× 24 kg) and Crates (× 20 kg).
 
---
 
## 1. Purpose and Goal
 
**Problem.** KHAGS sends apples to agents in different markets. The pattis (sale accounts) come in different formats, and nobody can show what a grower really earned per kg.
 
**Goal.** Calculate net realisation per kg after deductions, by market, variety, size and week.
 
**Success criteria**
 
- All 1,555 rows in the 12 monthly files are in one set, and every row is accounted for.
- Each market's gross price per kg is compared with the Agmarknet public price on the same day, and net realisation per kg is compared between markets.
- Payment delays are visible.
- Test case: Azadpur against Parala, Royal Delicious, size M, August.
- Running the pipeline twice gives the same result.
- No farmer name or phone number appears outside the raw files.
 
---
 
## 2. Main Rule
 
Every patti is turned into net realisation per kg.
 
- Markets are compared only for the same variety, size and week.
- Markets are compared with each other on net per kg (Azadpur against Parala, BRD R18).
- Gross per kg by market is shown beside net per kg, and each market's gross per kg is compared with the public modal price on the same day (BRD R12; client request of 21 December, see section 10).
 
---
 
## 3. Business Rules (BRD Section 11)
 
| Rule | Definition |
|---|---|
| Box and crate weight | 1 box = 24 kg; 1 crate = 20 kg |
| Rate basis | The AMOUNT column decides the basis (Decision Log D1). A rate under 300 is normally per kg; 300 to 5,000 is normally per box (rate ÷ 24 = per kg); a rate per quintal (rate ÷ 100 = per kg) is accepted where AMOUNT agrees. Rows where AMOUNT matches no reading are set aside from price measures and listed (D2) |
| Net realisation | Gross − commission − freight − labour. A value written on the patti takes priority |
| CA store | Treated as a separate market |
| Default commission | 6% at Azadpur; 5% elsewhere |
| Default freight | Rs 120 per box to Azadpur; Rs 40 per box to Parala and Bhattakufar |
| Default labour | Rs 25 per box |
 
---
 
## 4. Build and Tools
 
- **Stack:** Python, DuckDB with Parquet, Polars, pandera, Streamlit, Docker.
- **One command:** `make build` rebuilds everything.
- **Raw files** are never committed to Git.
- **Corrections** are rules in code, each with a stated reason.
 
---
 
## 5. Inputs
 
| Source | Detail |
|---|---|
| Pattis | `KHAGS_apple_pattis_Dec25_Nov26.zip`: 12 monthly files, 1,555 rows |
| Columns | TXN_NO, TXN_DATE, TYPE, PARTY_CODE, PARTY_NAME, MOBILE, VILLAGE, VARIETY, GRADE, QTY, UNIT, RATE, AMOUNT, MARKET, PAY_DATE, REMARKS, FREIGHT, COMMISSION |
| Public prices | Agmarknet, apple, from 1 December 2025 |
 
---
 
## 6. Cleaning and Row Accounting
 
### 6.1 Row outcomes
 
Every row ends in exactly one of three outcomes:
 
1. **Loaded.**
2. **Corrected.** The original value is kept in a column ending `_original`.
3. **Set aside.** The row goes to quarantine with a stated reason and is never deleted.
 
**Reconciliation check:** rows in = loaded + corrected + set aside, for each month and in total.
 
### 6.2 Rules by column
 
| Column | Rule |
|---|---|
| TXN_DATE | Several formats are parsed (for example 29-08-2026); an unreadable date is set aside |
| TYPE | Keep Patti, Sale and Agent patti. Collection and Purchase rows (member receipts, with no market or marked Society shed) are set aside and not counted as sales (Decision Log D5) |
| PARTY_NAME | Mapped through `agent_mapping.csv` |
| VARIETY | Royal, RD, Delicious and Royal Delicious = Royal Delicious; Red Gold and RG = Red Gold; Gala, Galla and Royal Gala = Gala; Granny, GS and Granny Smith = Granny Smith; Golden is kept separate (Decision Log A6; RG = Red Gold to be confirmed with the client) |
| GRADE | EL and XL are the same size and map to XL; L, M, S, ES and Pittu are mapped through `size_mapping.csv` |
| MARKET | Azadpur, Parala, Bhattakufar, Chandigarh, CA store |
| RATE and AMOUNT | The rate basis is found by checking RATE against AMOUNT: per kg, per box (÷ 24) or per quintal (÷ 100). Rows that match none are set aside from price measures and listed (D2); about 41 loaded rows are expected here |
| QTY and UNIT | Box × 24, Crate × 20, Kg × 1; see 6.3 |
| FREIGHT | The FREIGHT column wins; REMARKS is used only if the column is blank; if both are blank, the default applies |
| Farmers | Only `member_code` appears outside the raw files; see 6.3 |
 
### 6.3 Units and Farmer Codes
 
**Unit rule.** Every quantity is converted to kg (BRD R5, business rule 1). The 12 files contain three units:
 
| Unit | Rows in the 12 files | Conversion |
|---|---|---|
| Kg | 780 | × 1 |
| Boxes | 615 | × 24 |
| Crates | 160 | × 20 |
 
No row states a different box or crate weight, so the rule applies to every row. The clean table shows quantities in kg only (`qty_kg`, `qty_unit` = "kg"); the original QTY and UNIT stay in `raw_pattis`, linked by `row_id`. An unknown unit or a non-numeric quantity stops the run, and the message contains counts only.
 
**Farmer codes.** The files already carry farmer codes in the form F followed by four digits (for example F0123).
 
- Five member receipt rows (4 Purchase, 1 Collection) have no code in the file. They carry the placeholder `F-UNK`, which is **not a member identity**: these rows are unresolved, cannot be linked to any member, and are listed by row id in the data quality note.
- MOBILE and VILLAGE are dropped for every row, and farmer names are blanked, when the files are loaded. Agent names are business names and are kept.
- The members table (`dim_member`) holds `member_code` only: 90 member codes. The `F-UNK` placeholder is not included.
- The 111 farmer rows are 108 member receipts plus 3 exact duplicates of receipts (2 Collection, 1 Purchase). Duplicates are set aside before member receipts, so those 3 carry the reason `exact_duplicate`. No farmer code appears in the clean sales table, because member receipts are set aside from sales.
- 17 farmer names appear under more than one code. The codes are not merged, and this is reported in the data quality note.
- This step creates member codes only. It does not link any sale to a member (see section 10.2).
 
**Personal data.** Logs and run reports contain counts only. A scan searches outputs, logs, documents and code for phone numbers, farmer names and villages, and fails the run if it finds any (BRD Annexure A.4).
 
### 6.4 Checks
 
A failed check stops the run or sends the row to quarantine.
 
1. TXN_NO or date is invalid.
2. Quantity or gross amount is zero or negative.
3. Net amount is greater than gross.
4. Duplicate row.
5. TEST row.
6. Rate cannot be placed.
7. Variety or size is not mapped.
8. Personal data found in outputs, logs or code (scan).
 
---
 
## 7. Tables
 
**`fact_pattis`**
 
`patti_id`, `txn_date`, `sale_week`, `agent`, `market`, `variety`, `size`, `member_code`, `qty_kg`, `rate_per_kg`, `gross_amount`, `commission_total`, `freight_total`, `labour_total`, `net_amount`, `net_per_kg`, `days_to_payment`, `status`, `correction_notes`
 
**`fact_market_prices`**
 
`trade_date`, `sale_week`, `market_agmarknet`, `market_khags`, `variety_agmarknet`, `variety_khags`, `min_per_qtl`, `modal_per_qtl`, `max_per_qtl`, `modal_per_kg`, `arrivals_kg`, `source`, `match_status`
 
**`weekly_comparison`** (one row per week, variety, size and market)
 
`total_qty_kg`, `net_per_kg`, `commission_per_kg`, `freight_per_kg`, `labour_per_kg`, `gross_per_kg`, `agmarknet_modal_per_kg`, `gross_gap_vs_modal`, `gap_vs_agmarknet`, `patti_count`, `match_status`
 
- `gross_gap_vs_modal` = `gross_per_kg` − `modal_per_kg` (BRD R12).
- `gap_vs_agmarknet` = `net_per_kg` − `modal_per_kg` is an additional view.
 
**`dim_member`**
 
`member_code` only.
 
---
 
## 8. Measures
 
All measures are kg-weighted and on a net basis.
 
| Measure | Definition |
|---|---|
| Net per kg | (Gross − commission − freight − labour) ÷ qty_kg |
| Gross per kg | SUM(gross) ÷ SUM(qty_kg); shown beside net per kg |
| Deductions per kg | Total deduction ÷ qty_kg |
| Days to payment | Payment date − transaction date |
| Gross gap | `gross_per_kg` − `modal_per_kg`, for the same market, variety and day (R12) |
| Net gap | `net_per_kg` − `modal_per_kg`, for the same variety, size, week and market |
| Chandigarh | Compared with the Chandigarh public price if present; otherwise unmatched, with no gap |
| CA store | Separate market; compared with the Azadpur modal price in the sale month for the same variety and size, not on the same day |
 
---
 
## 9. Public Market Data (Agmarknet)
 
**Sources**
 
- **Main source:** CEDA, `agmarknet.ceda.ashoka.edu.in`.
- **Latest weeks:** `agmarknet.gov.in`.
- One main source is used for the year; the others only fill gaps.
 
**Handling**
 
- `modal_per_kg` = `modal_per_quintal` ÷ 100.
- Arrivals reported in tonnes or quintals are converted to kg.
- Checks: minimum ≤ modal ≤ maximum, and price above zero.
- Missing days are recorded in `missing_days.csv` and are never filled silently.
- Market names are mapped in `market_name_mapping.csv`.
- When several varieties are reported on one day, the variety mapping in the Decision Log (A6) is used. If there is no mapping, the row is marked unmatched and no variety is picked silently.
 
---
 
## 10. Change Requests (21 December 2026)
 
Both requests arrived after the design was first written. The client replied on 21 December 2026 at 12:42. Decisions are recorded in the decision log as D14 to D19, and open points as O7 and O8.
 
| Request | From | Status |
|---|---|---|
| Compare markets on gross price | Mr. R. Chauhan, President | **Agreed** (N. Thakur, 21 Dec): net price per kg is the main comparison; gross price is shown alongside, clearly labelled |
| Member page: a member's own lots, net per kg by market, against the society average | Ms. N. Thakur, Manager | **Agreed, conditional**: included in the January release only if the sale-to-member mapping is complete by 28 December; otherwise it moves to Release 2.0 and the client is told the same day |
 
### 10.1 Gross and net side by side (agreed)
 
- The market comparison page has a switch to show gross, net, or both.
- Labels make the difference obvious to members: "Gross price per kg (before deductions)" and "Net price per kg (after commission, freight and labour)".
- Net per kg is the main comparison between markets (BRD R18), because it is the amount the grower receives.
- Each market's gross per kg is compared with the public modal price on the same day (BRD R12), using `gross_gap_vs_modal`.
 
### 10.2 Member page (agreed, conditional on the mapping)
 
**Agreed by the client**
 
- Each member gets a unique code and a private PIN, and sees member codes only, with no names, phone numbers or villages (BRD Annexure A.4). A member never sees another member's lots.
- Society average: the kg-weighted average net price per kg for the same variety, size and week.
- R15 (share of each size by variety) moves to Release 2.0.
 
**The sale-to-member mapping (not yet built)**
 
- The client asked that the mapping (TXN_NO to member code) be built from the Collection and Purchase records.
- The current files do not contain this link: sales rows carry agent codes, and member codes appear only on the Collection and Purchase rows. The 108 receipts (90 member codes) total about 168,240 kg against about 2,108,160 kg in the loaded sales rows, and the two share no lot, truck or dispatch number. The receipts alone can therefore link only a small part of the sales.
- Inputs requested from the client (decision log O7): a register of which member's apples went into which dispatch or sale; otherwise the allocation rule the society uses; the member for each of the 5 receipt rows with no code; how PINs are issued; how to treat sales that cannot be linked.
- Checkpoint on 28 December (O8): if the mapping is not complete, the page moves to Release 2.0 and the client is told the same day.
 
**Design**
 
- New input table `member_lot_map` (`txn_no`, `member_code`), built from the agreed mapping.
- New table `member_lot_net`: for each member code, market, variety, size and week, the net per kg, and next to it the society average.
- The personal data scan covers the new input and outputs.
 
**Tests:** a member cannot see another member's code; the society average matches the dashboard; no personal data in outputs or logs.
 
**Effort and impact:** about 3 to 4 working days. R15 moves to Release 2.0.
 
**Risks:** the mapping is incomplete by 28 December; a privacy mistake exposing a member's lots; the 31 December dashboard date.

---

## 11. Measure Catalogue (Week 3)

Each measure is defined here once and computed in one SQL file under `measures/sql/`. Shared rules (week, usable rows, public price per day, benchmark) are in `00_base.sql`. Run `run_measures.py` to build the result tables; row counts are written to `data/measures/row_counts.csv`.

"Priced" rows are sales whose rate agrees with AMOUNT (D2). "Netted" rows are priced rows with every deduction known.

| BRD | Measure | Definition | SQL file | Result table(s) |
|---|---|---|---|---|
| R12 | Gross price against market price | SUM(gross) ÷ SUM(kg) by market, variety, size, day, minus that day's public modal | `r12_gross_vs_modal.sql` | `r12_gross_vs_modal`, `r12_unmatched` |
| R13 | Payment delay | PAY_DATE − TXN_DATE per paid patti: average, median, maximum by agent and market; unpaid listed separately | `r13_payment_delay.sql` | `r13_payment_delay`, `r13_unpaid` |
| R14 | Volume | SUM(kg) by market and week, all sales rows | `r14_volume.sql` | `r14_volume` |
| R15 | Size share | Size kg ÷ variety kg × 100 | `r15_size_share.sql` | `r15_size_share` |
| R16 | Deductions per kg | Commission, freight and labour ÷ kg for each netted patti | `r16_patti_deductions.sql` | `r16_patti_deductions`, `r16_excluded` |
| R17 | Net realisation per kg | SUM(net) ÷ SUM(kg) by market, variety, size, week | `r17_net_realisation.sql` | `r17_net_realisation` |
| R18 | Azadpur against Parala | R17 Azadpur − R17 Parala, same variety, size, week; month view for acceptance test 4 | `r18_azadpur_vs_parala.sql` | `r18_azadpur_vs_parala`, `r18_monthly` |
| Design §8 | Price received, net, against market price | Net per kg − kg-weighted modal, over pattis that have a public price | `t3_net_vs_modal.sql` | `t3_net_vs_modal` |
| Task (not in BRD) | Price paid against market price | Member receipt rate per kg − each public market's modal that day | `t1_price_paid.sql` | `t1_price_paid_vs_market` |
| Task (not in BRD) | Margin | Net received per kg − price paid per kg, same variety, size, week | `t2_margin.sql` | `t2_margin` |

### 11.1 Inputs

| Input | Used for |
|---|---|
| `data/clean/clean_pattis.parquet` (week 2) | All sales measures |
| `data/clean/raw_pattis.parquet` (week 2) | Member receipts (price paid, margin) and row accounting |
| `data/market/fact_market_prices.parquet` (week 3) | `date`, `khags_market`, `variety`, `modal_per_kg` |

The week 2 table holds quantities in kg and the other fields as text. `measures/load.py` applies the section 6 rules (dates, names, rate basis, deductions) before the SQL runs.

### 11.2 Working assumptions to confirm with the client

- **Public variety names are matched exactly.** Agmarknet reports "Delicious" and "Royal Delicious" as separate series with very different prices, so they are not merged (A6 is applied to the client's files only). Gala, Red Gold and Granny Smith have no public series and are unmatched. Coverage is listed in `measure_row_counts.md`.
- **Price paid and margin** are not named in the BRD. The definitions above are Team 20 working definitions. Receipts are used only for these two measures and stay out of sales measures (D5). No sale is linked to a member or lot.
- **Freight for Chandigarh and CA store** (O1): where nothing is written on the patti, net is left unknown and the row is listed in `r16_excluded`. A default can be set in `load.py` once agreed.
- **CA store benchmark** (O3): mean of the Azadpur daily modal prices in the sale month, same variety.
- **Chandigarh** (O2) has no public market assigned. There is no fallback to an earlier day for missing prices.
- **R15** stays in Release 1.0 under assumption A11, which applies only if the member page has moved to Release 2.0 (O8).
