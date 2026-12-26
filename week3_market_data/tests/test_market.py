import shutil
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from market import build, common, register

MAPPING = Path(__file__).resolve().parent.parent / "config" / "market_name_mapping.csv"


def months():
    return pd.period_range("2025-12", "2026-11", freq="M")


def ceda_prices(skip_month=None, modal=9000, extra_rows=()):
    rows = []
    for mo in months():
        if str(mo) == skip_month:
            continue
        d = mo.start_time + pd.Timedelta(days=3)
        for market, state in [("Azadpur", "Delhi"), ("Parala", "Himachal Pradesh"), ("Bhattakufar", "Himachal Pradesh")]:
            rows.append({"date": d.strftime("%Y-%m-%d"), "state_name": state, "market_name": market, "commodity_name": "Apple",
                         "variety": "Royal Delicious", "grade": "Large", "min_price": modal - 1000, "max_price": modal + 1000,
                         "modal_price": modal})
        rows.append({"date": d.strftime("%Y-%m-%d"), "state_name": "Delhi", "market_name": "Azadpur", "commodity_name": "Pineapple",
                     "variety": "Other", "grade": "FAQ", "min_price": 1, "max_price": 3, "modal_price": 2})
        rows.append({"date": d.strftime("%Y-%m-%d"), "state_name": "Himachal Pradesh", "market_name": "Shimla",
                     "commodity_name": "Apple", "variety": "Golden", "grade": "FAQ", "min_price": 2000, "max_price": 4000, "modal_price": 3000})
    rows += list(extra_rows)
    return pd.DataFrame(rows)


def ceda_arrivals(skip_month=None):
    rows = []
    for mo in months():
        if str(mo) == skip_month:
            continue
        d = mo.start_time + pd.Timedelta(days=3)
        for market, state in [("Azadpur", "Delhi"), ("Parala", "Himachal Pradesh"), ("Bhattakufar", "Himachal Pradesh")]:
            rows.append({"date": d.strftime("%Y-%m-%d"), "state_name": state, "market_name": market,
                         "commodity_name": "Apple", "quantity": 12.5})
    return pd.DataFrame(rows)


@pytest.fixture()
def work(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config").mkdir(); shutil.copy(MAPPING, tmp_path / "config" / "market_name_mapping.csv")
    (tmp_path / "dl").mkdir()
    return tmp_path


def reg(work, name, df, kind, source="CEDA", role="main", day="2026-12-25"):
    f = work / "dl" / name; df.to_csv(f, index=False)
    register.register(f, source, kind, role, "https://example.org", "test steps", day)
    return f


def test_register_keeps_file_unchanged_and_records_it(work):
    f = reg(work, "p.csv", ceda_prices(), "price")
    saved = list((work / "data" / "market_raw").glob("*.csv"))
    assert len(saved) == 1 and "downloaded_2026-12-25" in saved[0].name
    assert saved[0].read_bytes() == f.read_bytes()
    m = common.read_manifest()
    assert m.loc[0, "sha256"] == common.sha256_file(f) and m.loc[0, "source"] == "CEDA"


def test_good_download_passes_and_builds_tables(work):
    reg(work, "p.csv", ceda_prices(), "price"); reg(work, "a.csv", ceda_arrivals(), "arrival")
    build.build()
    t = duckdb.sql("select * from read_parquet('data/market/fact_market_prices.parquet')").df()
    assert set(t["khags_market"]) == {"Azadpur", "Parala", "Bhattakufar"} and len(t) == 36   # Pineapple and Shimla are left out
    assert (t["modal_per_kg"] == 90).all()                                                   # Rs 9,000 per quintal = Rs 90 per kg
    a = duckdb.sql("select * from read_parquet('data/market/fact_market_arrivals.parquet')").df()
    assert (a["arrivals_kg"] == 12500).all() and (a["arrivals_quintals"] == 125).all()      # 12.5 tonnes
    assert "All checks passed" in Path("docs/market_data_log.md").read_text()
    assert len(pd.read_csv("data/market/missing_days.csv")) > 1000                          # days with no data are listed


def test_a_missing_month_stops_the_run(work):
    reg(work, "p.csv", ceda_prices(skip_month="2026-03"), "price"); reg(work, "a.csv", ceda_arrivals(), "arrival")
    with pytest.raises(SystemExit):
        build.build()
    assert "no prices at any client market in: 2026-03" in Path("docs/market_data_log.md").read_text()


def test_wrong_range_stops_the_run(work):
    short = ceda_prices(); short = short[short["date"] < "2026-11-01"]
    short_a = ceda_arrivals(); short_a = short_a[short_a["date"] < "2026-11-01"]
    reg(work, "p.csv", short, "price"); reg(work, "a.csv", short_a, "arrival")
    with pytest.raises(SystemExit):
        build.build()
    assert "the data ends in 2026-10, not 2026-11" in Path("docs/market_data_log.md").read_text()


def test_bad_prices_and_wrong_unit_are_caught(work):
    bad = ceda_prices(extra_rows=[{"date": "2026-08-10", "state_name": "Delhi", "market_name": "Azadpur", "commodity_name": "Apple",
                                   "variety": "Gala", "grade": "FAQ", "min_price": 9000, "max_price": 8000, "modal_price": 8500}])
    reg(work, "p.csv", bad, "price"); reg(work, "a.csv", ceda_arrivals(), "arrival")
    with pytest.raises(SystemExit):
        build.build()
    assert "break min <= modal <= max" in Path("docs/market_data_log.md").read_text()


def test_prices_per_kg_are_flagged_as_not_per_quintal(work):
    reg(work, "p.csv", ceda_prices(modal=90), "price"); reg(work, "a.csv", ceda_arrivals(), "arrival")
    with pytest.raises(SystemExit):
        build.build()
    assert "does not look like Rs per quintal" in Path("docs/market_data_log.md").read_text()


def test_portal_style_file_and_fill_source(work):
    p = ceda_prices(); full = p[p["state_name"].notna()]
    main = full[full["date"] < "2026-11-01"]
    portal = full[full["date"] >= "2026-11-01"].rename(columns={
        "state_name": "State", "market_name": "Market", "commodity_name": "Commodity", "variety": "Variety", "grade": "Grade",
        "min_price": "Min Price", "max_price": "Max Price", "modal_price": "Modal Price", "date": "Arrival_Date"})
    portal["Arrival_Date"] = pd.to_datetime(portal["Arrival_Date"]).dt.strftime("%d/%m/%Y")
    reg(work, "p.csv", main, "price"); reg(work, "portal.csv", portal, "price", source="Agmarknet portal", role="fill")
    reg(work, "a.csv", ceda_arrivals(), "arrival")
    build.build()
    t = duckdb.sql("select source, count(*) n from read_parquet('data/market/fact_market_prices.parquet') group by 1").fetchall()
    assert dict(t) == {"CEDA": 33, "Agmarknet portal": 3}                      # the source of each row is kept


def test_changed_raw_file_is_detected(work):
    reg(work, "p.csv", ceda_prices(), "price"); reg(work, "a.csv", ceda_arrivals(), "arrival")
    next((work / "data" / "market_raw").glob("*price*.csv")).write_text("tampered")
    with pytest.raises(SystemExit):
        build.build()
    assert "has changed since it was registered" in Path("docs/market_data_log.md").read_text()


def test_newer_agmarknet_column_names_are_recognised():
    raw = pd.DataFrame({"State Name": ["Delhi"], "District Name": ["Delhi"], "Market Name": ["Azadpur"], "Commodity": ["Apple"],
                        "Variety": ["Royal Delicious"], "Grade": ["FAQ"], "Arrivals (Tonnes)": ["12.5"],
                        "Min Price (Rs./Quintal)": ["8,000"], "Max Price (Rs./Quintal)": ["10,000"],
                        "Modal Price (Rs./Quintal)": ["9,000"], "Reported Date": ["05 Jul 2026"]})
    t, has_price, has_arr, unit = common.standardise(raw)
    assert has_price and has_arr and unit == "tonne"
    assert common.to_number(t["modal_price"]).iloc[0] == 9000 and str(common.parse_dates(t["date"]).iloc[0].date()) == "2026-07-05"
