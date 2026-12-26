# How to download the public market data (Agmarknet, apple)

> **Source actually used:** Agmarknet portal (agmarknet.gov.in), Daily Price and Arrival reports, downloaded 2026-12-25 for December 2025 to November 2026. CEDA's data ended on 30/10/2025, so it was not used. Credit Agmarknet (Directorate of Marketing & Inspection) in the dashboard and report.

**What you need:** daily prices (min, max, modal, Rs per quintal) and daily arrivals for **apple** at **Azadpur (Delhi)**, **Parala** and **Bhattakufar (Shimla district, Himachal Pradesh)**, for **1 December 2025 to 30 November 2026**, the same twelve months as the transaction files.

**Rules from the project note (LV/DEL/NOTE/2026-151):** use one main source for the year and the others only to fill gaps or check. Keep each download exactly as downloaded. Do not open and re-save it in Excel. Download a month or a quarter at a time if a download times out. Public data is never edited by hand.

> Note: these steps follow the published descriptions of the three sites. The pages may be laid out differently from what is written here. If a button has a different name, choose the closest one. If you get stuck, send me a screenshot.

## Step 1: Main source, CEDA (Ashoka University)

Site: `agmarknet.ceda.ashoka.edu.in`. It is a cleaned copy of Agmarknet. Its README says raw files can be downloaded as CSV, with these columns:

- Prices: `date, state_name, district_name, market_name, commodity_name, variety, grade, min_price, max_price, modal_price` (Rs per quintal).
- Arrivals: `date, state_name, district_name, market_name, commodity_name, quantity` (tonnes).

1. Open the site and find the **raw data download** option.
2. Choose **Commodity = Apple**.
3. Choose the states **Delhi** and **Himachal Pradesh**.
4. Choose the period **December 2025 to November 2026**.
5. Download the **price** file and the **arrival** file (two files). Download one state at a time if the site asks.

CEDA is updated monthly, so the latest weeks may be missing. If the check later says the data ends before November 2026, fill the missing weeks from Step 2.

## Step 2: Fill gaps and check, the Agmarknet portal

Site: `agmarknet.gov.in`, menu **Price and Arrivals**, report **Commodity-wise Daily Report** (the page is `PriceAndArrivals/CommoditywiseDailyReport.aspx`).

1. Set **Commodity = Apple**, the **State** and the **Market**, and the **date range** you need (a month at a time).
2. Run the report and use its **Excel or CSV** download.
3. Repeat for each market and each period you need. Reports are built in the browser, so a long range needs several downloads.

## Step 3 (optional): Second check, data.gov.in

Search **Variety-wise Daily Market Prices Data of Commodity** at `data.gov.in`. It holds prices only (no arrivals). The current-day dataset holds only recent days. Use it only to check a few numbers.

## Step 4: Register every download (keeps it unchanged and records the source)

Run once for each file you downloaded. Put your own file path in `--file`:

```powershell
python -m market.register --file "C:\Users\A\Downloads\apple_prices.csv" --source CEDA --kind price --url https://agmarknet.ceda.ashoka.edu.in --note "Apple; Delhi and Himachal Pradesh; Dec 2025 to Nov 2026; raw CSV"
python -m market.register --file "C:\Users\A\Downloads\apple_arrivals.csv" --source CEDA --kind arrival --url https://agmarknet.ceda.ashoka.edu.in --note "Apple arrivals; same period"
```

For a file that fills the latest weeks, add `--role fill --source "Agmarknet portal" --kind price_and_arrival` (or `price` if the file has no arrivals). The note should say exactly which choices you made, so a reviewer can repeat them.

Each command copies the file unchanged into `data/market_raw/` with the download date in its name, records its checksum, source, kind, date, link and steps in `docs/market_data_sources.csv`, and prints the number of rows and the date range of the file.

## Step 5: Check and build

```powershell
python -m market.build
```

This checks the downloads and writes the tables. Open `docs/market_data_log.md` to read the result.

## If the check fails

| Message | What it means | What to do |
|---|---|---|
| the data starts in ..., not 2025-12 | The download begins in the wrong month | Download again with the period December 2025 to November 2026 |
| the data ends in ..., not 2026-11 | The latest weeks are missing (CEDA updates monthly) | Add the missing weeks from the Agmarknet portal with `--role fill` |
| no prices (or arrivals) at any client market in: ... | A whole month is missing | Download that month and register it |
| no apple rows at all for Parala (or another market) | The market name or the state in the download is wrong | Check the state and the market name. The log lists other Himachal apple markets found |
| ... break min <= modal <= max | A price row is wrong in the source | Do not edit it. Note it and ask Veda or the client |
| does not look like Rs per quintal | The prices are in another unit | Check the unit of the download and the file you chose |
| the raw file has changed since it was registered | A raw file was edited or re-saved | Delete it and download it again |

## What "missing days" means

Markets do not report every day (holidays, strikes, and months with no apple trade). The build lists every day with no price or no arrivals in `data/market/missing_days.csv` and counts them in the log. Nothing is filled. If a later comparison uses the previous trading day, it must say so and count how often (assumption A8).
