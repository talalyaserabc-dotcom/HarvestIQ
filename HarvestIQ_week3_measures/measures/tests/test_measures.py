"""One test per measure, on made-up rows (no client data)."""
import sys
from pathlib import Path
import duckdb
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import load
from run_measures import compute


def patti(pid, market, gross, net, days):
    return dict(patti_id=pid, txn_date=pd.Timestamp("2026-08-04"), agent=market + " agent", market=market,
                variety="Gala", size="M", qty_kg=240.0, rate_per_kg=gross / 240, gross_amount=gross,
                commission_total=gross * 0.05, freight_total=gross - net - gross * 0.05 - 250,
                labour_total=250.0, net_amount=net, days_to_payment=days)


@pytest.fixture(scope="module")
def con():
    frames = {
        "fact_pattis": pd.DataFrame([patti("a", "Azadpur", 24000.0, 19200.0, 10.0),
                                     patti("p", "Parala", 21600.0, 18000.0, None)]),
        "fact_receipts": pd.DataFrame([dict(receipt_id="x", txn_date=pd.Timestamp("2026-08-04"),
                                            variety="Gala", size="M", qty_kg=240.0, rate_per_kg=70.0)]),
        "market_prices": pd.DataFrame([dict(trade_date=pd.Timestamp("2026-08-04"), market="Azadpur",
                                            variety="Gala", modal_per_kg=90.0)]),
    }
    c = duckdb.connect()
    for name, df in frames.items():
        c.register("tmp", df)
        c.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp")
        c.unregister("tmp")
    compute(c)
    return c


def one(con, sql):
    return con.execute(sql).fetchone()


def test_r12(con):
    assert one(con, "SELECT gross_per_kg, gross_gap_vs_modal FROM r12_gross_vs_modal") == (100, 10)
    assert one(con, "SELECT patti_id FROM r12_unmatched") == ("p",)


def test_r13(con):
    assert one(con, "SELECT avg_days FROM r13_payment_delay") == (10,)
    assert one(con, "SELECT unpaid_gross_amount FROM r13_unpaid") == (21600,)


def test_r14(con):
    assert one(con, "SELECT SUM(total_qty_kg) FROM r14_volume") == (480,)


def test_r15(con):
    assert one(con, "SELECT share_pct FROM r15_size_share") == (100,)


def test_r16(con):
    assert one(con, "SELECT commission_per_kg, labour_per_kg, net_per_kg FROM r16_patti_deductions "
                    "WHERE patti_id = 'a'") == (5.0, 1.04, 80.0)


def test_r17_r18(con):
    assert one(con, "SELECT net_per_kg FROM r17_net_realisation WHERE market = 'Parala'") == (75,)
    assert one(con, "SELECT azadpur_minus_parala, better_market FROM r18_azadpur_vs_parala") == (5, "Azadpur")


def test_net_vs_modal(con):
    assert one(con, "SELECT net_gap_vs_modal FROM t3_net_vs_modal") == (-10,)


def test_price_paid_and_margin(con):
    assert one(con, "SELECT paid_gap_vs_modal FROM t1_price_paid_vs_market") == (-20,)
    assert one(con, "SELECT margin_per_kg FROM t2_margin") == (7.5,)


@pytest.mark.parametrize("rate,amount,expected", [(100, 24000, 100), (2400, 24000, 100),
                                                  (10000, 24000, 100), (100, 500, None)])
def test_rate_basis(rate, amount, expected):
    assert load.rate_per_kg(rate, amount, 240) == expected


def test_public_delicious_is_not_merged_into_royal_delicious(tmp_path):
    frame = pd.DataFrame([dict(date=pd.Timestamp("2026-08-04"), khags_market="Azadpur", variety=v, modal_per_kg=m)
                          for v, m in [("Royal Delicious", 120.0), ("Delicious", 50.0)]])
    duckdb.from_df(frame).write_parquet((tmp_path / "fact_market_prices.parquet").as_posix())
    p = load.load_prices(tmp_path)
    assert p[p.variety == "Royal Delicious"].modal_per_kg.tolist() == [120.0]
