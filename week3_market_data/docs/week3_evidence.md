# Evidence: Agmarknet daily prices and arrivals downloaded for the client's markets and commodity over twelve months
 
Commands (from the project folder, with .venv active):
 
    python -m market.register --file "<downloaded file>" --source "Agmarknet portal" --kind price ...     (once per file)
    python -m market.build
    python -m pytest -q
 
| Done when | Evidence | Where |
|---|---|---|
| The downloaded file contains daily prices and arrivals for the client's markets and commodity for all twelve months | Check "no prices / arrivals in any month" passes; table of days with data by market and month | `docs/market_data_log.md` |
| The date range starts and ends on the same months as the transaction files | Range check against the transaction months (2025-12 to 2026-11) passes | `docs/market_data_log.md` |
| The raw download file is saved unchanged in the data folder, or its download location is recorded | File copied byte for byte to `data/market_raw/`; checksum before and after loading match; source, link, date and steps recorded | `docs/market_data_sources.csv`, `docs/market_data_log.md` |
| Start here: search Variety-wise Daily Market Prices; commodity and markets from the BRD; first and last month to match the transaction files | Apple; Azadpur, Parala, Bhattakufar; 2025-12 to 2026-11 | `docs/market_data_howto.md`, `config/market_name_mapping.csv` |
 
Days with no data are listed in `data/market/missing_days.csv` and counted in the log; none are filled.
 
Screenshot (days with data, missing days, result, 9 tests passed): `Screenshots/week3_market_data.png`
 