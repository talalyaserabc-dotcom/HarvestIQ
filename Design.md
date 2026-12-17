Design Document - KHAGS Apple Sales Realisation Analytics
Project: HarvestIQ

What We Are Building
 Problem:KHAGS sends apples to agents in different markets. Pattis come in different formats. Nobody can show what a grower really earned per kg.

 Design - Apple Sales Realisation Analytics
1. GOAL
Net/kg after deductions, by market, variety, size, week. Success: 1555 rows/12 files in 1 set; Net vs Agmarknet same day; Delays visible; Test: Azadpur vs Parala, Royal Delicious, M, August; Run twice=same; No farmer name/phone outside raw.
2. MAIN RULE
Every patti -> Net/kg. Compare ONLY same variety+size+week, on Net/kg only. All comparisons and all gaps use Net/kg, not gross. Gross/kg is reference only, never the basis for any comparison or gap.
3. RULES (BRD 11)
Box=24kg, Crate=20kg. RATE: <300=per kg, 300-5000=per box, >5000=quarantine. Net=Gross-Commission-Freight-Labour, patti wins. CA store=separate. Defaults: Commission 6% Azadpur, 5% else; Freight Rs120/box Azadpur, Rs40/box Parala/Bhattakufar; Labour Rs25/box.
4. BUILD
Python, DuckDB+Parquet, Polars, pandera, Streamlit, Docker. `make build` rebuilds all. Raw never in git. Corrections = rule in code + reason.
5. INPUTS
Pattis: apple_pattis_Dec25_Nov26.zip, 12 files, 1555 rows. Cols: TXN_NO, TXN_DATE, TYPE, PARTY_NAME, VARIETY, GRADE, QTY, UNIT, RATE, MARKET, FREIGHT, COMMISSION, REMARKS. Public: Agmarknet Apple, 1 Dec 2025+.
6. CLEANING + ROWS
Every row -> Loaded / Corrected (keep *_original) / Set Aside (quarantine+reason, never deleted). Check: In = Loaded+Corrected+Set Aside.
TXN_DATE parse 29-08-2026 etc else quarantine. TYPE: Keep Patti+Sale only. Purchase, Collection and Society shed rows are Set Aside, not counted as sales. See Decision Log D2. PARTY_NAME via agent_mapping.csv. VARIETY: Royal/RD=Royal Delicious, RG=Red Gold, Gala=Gala, GS=Granny Smith, Golden=Golden Delicious. GRADE: EL=XL (same size -> XL), L,M,S,ES,Pittu via size_mapping.csv. MARKET: Azadpur, Parala, Bhattakufar, Chandigarh, CA store. QTY: Box*24, Crate*20, Kg*1. FREIGHT: FREIGHT column wins; REMARKS only if column blank. If both blank, defaults. Farmer: only member_code outside raw.
Checks: 1 TXN_NO/date bad 2 qty/gross<=0 3 net>gross 4 duplicate 5 TEST 6 RATE unplaceable 7 Variety/Size unmapped -> stop/quarantine.
7. TABLES
fact_pattis: patti_id, txn_date, sale_week, agent, market, variety, size, member_code, qty_kg, rate_per_kg, gross_amount, commission/freight/labour_total, net_amount, net_per_kg, days_to_payment, status, correction_notes
fact_market_prices: trade_date, sale_week, market_agmarknet, market_khags, variety_agmarknet, variety_khags, min/modal/max_per_qtl, modal_per_kg, arrivals_kg, source, match_status
weekly_comparison (week+variety+size+market): total_qty_kg, net_per_kg, commission/freight/labour_per_kg, agmarknet_modal_per_kg, gap_vs_agmarknet, patti_count, match_status, gross_per_kg_reference_only. Definition: gross_per_kg_reference_only is shown for reference only. It is never used for comparison or gap. Gap = net_per_kg - modal_per_kg only.
8. MEASURES (weighted, Net basis)
Net/kg=(Gross-Commission-Freight-Labour)/qty_kg. Gross/kg=SUM(gross)/SUM(qty_kg) reference only. Deductions/kg=total/qty_kg. Days=payment-txn_date. Gap=net_per_kg-modal_per_kg (same variety+size+week+market). Chandigarh: if Chandigarh public price present, compare to it; else unmatched, no gap. CA store: separate, compare to Azadpur modal in sale month (same variety+size), not same-day.
9. AGMARKNET
Main: CEDA agmarknet.ceda.ashoka.edu.in. Latest: agmarknet.gov.in. ONE main source, others for gaps. modal_per_kg=modal_per_quintal/100. Arrivals tonnes/quintals->kg. Check min<=modal<=max, price>0. Missing -> missing_days.csv, never fill silently. Markets in market_name_mapping.csv. Many varieties/day -> use the variety mapping in Decision Log D9; if no mapping, mark unmatched, do not pick silently.



