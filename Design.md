Design Document - KHAGS Apple Sales Realisation Analytics
Project: HarvestIQ

1. What We Are Building

Problem:KHAGS sends apples to agents in different markets. Pattis come in different formats. Nobody can show what a grower really earned per kg.
Goal: To Show net realisation per kg after all deductions, by market, variety, size and week.

Success means:
1. 1,555 rows from 12 files in one clean set
2. Net/kg after commission, freight, labour
3. Gross price vs Agmarknet mandi price on same day
4. Agent payment delays visible
5. Acceptance test passes: Azadpur vs Parala, Royal Delicious, Size M, August
6. Pipeline run twice = same result
7. No farmer name / phone outside raw files


2. The Main Rule

*Every patti becomes net realisation per kg after commission, freight and labour.
*Markets are compared ONLY for same variety, size and week.

3. Business Rules - this is From BRD Section 11

1. Box = 24 kg, Crate = 20 kg unless patti says otherwise 
2. RATE: Below 300 = per kg, 300 to 5,000 = per box, Above 5,000 = quarantine 
3. Size grades compared with market modal price 
4 . Net = Gross - Commission - Freight - Labour. If blank, use defaults below. If patti says otherwise, patti wins. 
5. Agent paid = full net amount received 
6. CA store = separate market 

Defaults :

Deduction | Default 
Commission | 6% in Azadpur, 5% elsewhere 
Freight | Rs 120 / box to Azadpur, Rs 40 / box to Parala & Bhattakufar 
Labour  Rs 25 / box 

4. Technology

Python 3.11+, DuckDB + Parquet, Polars / pandas, pandera / Great Expectations, Streamlit, Docker, GitHub Actions.

Repo Structure:
data/raw/pattis/        - 12 files, gitignored
data/raw/agmarknet/    - as downloaded
src/                   - http://load.py, http://clean.py, http://validate.py, http://measures.py, http://build.py
data/clean/            - *.parquet
app/                   - streamlit_app.py
docs/                  - data_quality_note.md, http://decisions.md
http://design.md

5. Input Files

Pattis: `KHAGS_apple_pattis_Dec25_Nov26.zip`
12 monthly files, Dec 2025 to Nov 2026, 1,555 rows total. Mostly Jul - Oct.
Columns: TXN_NO, TXN_DATE, TYPE, PARTY_NAME, VARIETY, GRADE, QTY, UNIT, RATE, MARKET, FREIGHT, COMMISSION, REMARKS
Public Prices: Agmarknet, Apple, 1 Dec 2025 to latest date.

6. How We Clean Pattis

6.1 Every Row Must Be Accounted For

Each row goes to only one place:
Loaded - clean
Loaded with correction - original value kept in `_original` column
Set Aside - in quarantine table with reason, never deleted
Check: `Rows in file = Loaded + Corrected + Set Aside`

6.2 Standardisation

Field How We Clean It 

| TXN_DATE | Parse `29-08-2026`, `05-08-2026`, `13/08/26`. If cannot parse, quarantine. |
| TYPE | Keep Patti + Sale. Purchase / Collection = set aside. [TO CONFIRM] |
| PARTY_NAME | One agent has many names. Use `agent_mapping.csv`. Client confirms list. |
| VARIETY | Royal / RD / Delicious = Royal Delicious, RG = Red Gold, Gala / Galla = Gala, GS / Granny = Granny Smith, Golden = Golden Delicious. Keep raw + standard. |
| GRADE / Size | EL, XL, L, M, S, ES, Pittu, Medium, Extra Large. Use `size_mapping.csv`. EL vs XL same or not? [TO CONFIRM] |
| MARKET | Azadpur, Parala, Bhattakufar (= Shimla), Chandigarh, CA store. Society shed = not a sale. |
| QTY / UNIT | Boxes x 24 = kg, Crates x 20 = kg, Kg x 1 = kg. Keep original qty + unit. |
| RATE | Below 300 = per kg. 300-5000 = per box. Above 5000 = quarantine. |
| FREIGHT / COMMISSION | Can be `110/box`, `2.5/kg`, `5%`, blank, or in REMARKS. If blank, use Rule 4 defaults. |
| LABOUR | Rarely in patti. Default Rs 25 / box. |
| Farmer | Only `member_code` outside raw. No name / phone in dashboard, report, logs. Mapping file stays outside repo. |

6.3 Validation Checks

Fail = stop run or send to quarantine:
1. TXN_NO missing or TXN_DATE cannot parse
2. qty_kg <= 0 or gross <= 0
3. net > gross
4. Exact duplicate row
5. Test row - TXN_NO = TEST, RATE = 0 / 1
6. RATE cannot be placed by Rule 2
7. Variety / Size not mapped

7. Clean Tables

7.1 fact_pattis - One row per patti line
`patti_id, source_file, txn_date, sale_week, type, agent, market, variety, size, member_code, qty_kg, qty_original, unit_original, rate_per_kg, gross_amount, commission_total, freight_total, labour_total, net_amount, net_per_kg, payment_date, days_to_payment, status, correction_notes`
7.2 fact_market_prices - Agmarknet daily
`trade_date, sale_week, market_agmarknet, market_khags, variety_agmarknet, variety_khags, min_per_qtl, modal_per_qtl, max_per_qtl, modal_per_kg, arrivals_kg, source, download_date, source_file`
7.3 weekly_comparison - For dashboard
Grouped by `sale_week + variety + size + market`:
`total_qty_kg, gross_per_kg, net_per_kg, commission_per_kg, freight_per_kg, labour_per_kg, agmarknet_modal_per_kg, gap_vs_agmarknet, patti_count`

8. How We Calculate Measures

All measures defined once in `src/measures.py`.

 Measure  Formula 
| Gross / kg | SUM(gross) / SUM(qty_kg) - weighted, never simple average |
| Commission / kg | commission_total / qty_kg |
| Freight / kg | freight_total / qty_kg |
| Labour / kg | labour_total / qty_kg |
| **Net / kg** | **(Gross - Commission - Freight - Labour) / qty_kg** |
| Days to Payment | payment_date - txn_date |
| Gap vs Modal | gross_per_kg - modal_per_kg (same market, same day) |

9. Public Market Data - Agmarknet

Main Source:CEDA Agri Market Data - agmarknet.ceda.ashoka.edu.in
For latest weeks: Agmarknet portal - agmarknet.gov.in
For checking:data.gov.in - Variety-wise Daily Market Prices

Rules:
1. Use ONE main source for the year. Others only for gaps.
2. Keep files as downloaded. Never re-save in Excel.
3. File name: `agmarknet_apple_<source>_<downloaded_YYYY-MM-DD>.csv`
4. Convert: `modal_per_kg = modal_per_quintal / 100`
5. Arrivals: Check if tonnes or quintals. Convert to kg.
6. Check: min <= modal <= max, price > 0, one row per market + variety + day
7. Missing days go to `missing_days.csv`. Never fill silently.
8. Map every BRD market name to Agmarknet name in `market_name_mapping.csv`
9. If a market reports many varieties in one day, ask client which one to compare. Do not pick silently.

10. Dashboard + Report

Streamlit. Mobile-first. Loads in under 5 seconds.

10.1 Weekly Patti Summary - Exact Client Format

KOTGARH HILLS APPLE GROWERS SOCIETY
Thanedar, P.O. Kotgarh, Tehsil Kumarsain, Dist. Shimla 172034
WEEKLY PATTI SUMMARY
Week: [sale_week]

| Market | Kg | Gross/kg | Commission | Freight | Labour | Net/kg |

Azadpur 
Parala 
Bhattakufar 
Chandigarh 
CA store 

Footer: Accountant __________ Manager __________

Commission / Freight / Labour in this table = per kg [TO CONFIRM]
