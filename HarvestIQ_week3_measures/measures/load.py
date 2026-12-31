"""Reads the team's week 2 and week 3 tables and prepares the measure inputs."""
import re
from pathlib import Path
import duckdb
import pandas as pd

# Open point O1: no agreed freight default for Chandigarh / CA store. None = leave unknown.
FREIGHT_DEFAULT = {"Azadpur": 120, "Parala": 40, "Bhattakufar": 40, "Chandigarh": None, "CA store": None}
UNIT_KG = {"Kg": 1, "Boxes": 24, "Crates": 20}
VARIETY = {"Royal": "Royal Delicious", "RD": "Royal Delicious", "Delicious": "Royal Delicious",
           "Royal Delicious": "Royal Delicious", "Red Gold": "Red Gold", "RG": "Red Gold",
           "Gala": "Gala", "Galla": "Gala", "Royal Gala": "Gala", "Granny": "Granny Smith",
           "GS": "Granny Smith", "Granny Smith": "Granny Smith", "Golden": "Golden"}
SIZE = {"EL": "XL", "XL": "XL", "Extra Large": "XL", "L": "L", "Large": "L", "M": "M", "Medium": "M",
        "S": "S", "Small": "S", "ES": "ES", "Extra Small": "ES", "Pittu": "Pittu", "Pitto": "Pittu"}
MARKET = {"Azadpur": "Azadpur", "Delhi Azadpur": "Azadpur", "Parala": "Parala", "Bhattakufar": "Bhattakufar",
          "Shimla (Bhattakufar)": "Bhattakufar", "Chandigarh": "Chandigarh", "CA store": "CA store"}
DATE_FORMATS = ["%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%b-%y"]


def parse_date(s):
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    for fmt in DATE_FORMATS:
        out = out.fillna(pd.to_datetime(s.str.strip(), format=fmt, errors="coerce").astype("datetime64[ns]"))
    return out


def number(text):
    m = re.search(r"\d+(\.\d+)?", text)
    return float(m.group()) if m else None


def written(column, remarks, word):
    """Deduction text written on the patti: the column wins, else REMARKS (decision D3)."""
    if column.strip():
        return column.strip()
    return remarks.strip() if remarks.strip().lower().startswith(word) else ""


def rate_per_kg(rate, amount, qty_kg):
    """AMOUNT decides the basis: per kg, per box (/24) or per quintal (/100). None if none agrees."""
    fits = [(abs(amount - rate / d * qty_kg) / amount, rate / d) for d in (1, 24, 100)]
    error, value = min(fits)
    return value if error < 0.005 else None


def deductions(r, gross, qty_kg):
    boxes = qty_kg / 24
    c = written(r.COMMISSION, r.REMARKS, "commission")
    pct = number(c) if c else (6 if r.market == "Azadpur" else 5)
    f = written(r.FREIGHT, r.REMARKS, "freight")
    if f:
        value = number(f)
        freight = value * (qty_kg if f.lower().endswith("/kg") else boxes)
    else:
        default = FREIGHT_DEFAULT[r.market]
        freight = None if default is None else default * boxes
    lab = written("", r.REMARKS, "labour")
    labour = (number(lab.split(" ", 1)[1]) if lab else 25) * boxes
    return gross * pct / 100, freight, labour


def read_parquet(path):
    if not Path(path).is_file():
        raise SystemExit(f"File not found: {path}")
    return duckdb.read_parquet(Path(path).as_posix()).df()


def require(df, cols, name):
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise SystemExit(f"{name} is missing columns: {', '.join(missing)}")


def build(clean_dir):
    """Returns (fact_pattis, fact_receipts, set_aside, row_accounting).

    Sales come from clean_pattis.parquet. Member receipts and set-aside reasons come from raw_pattis.parquet.
    """
    clean_dir = Path(clean_dir)
    clean = read_parquet(clean_dir / "clean_pattis.parquet")
    raw = read_parquet(clean_dir / "raw_pattis.parquet")
    text_cols = ["row_id", "TXN_NO", "TXN_DATE", "TYPE", "PARTY_NAME", "VARIETY", "GRADE", "RATE", "AMOUNT",
                 "MARKET", "PAY_DATE", "REMARKS", "FREIGHT", "COMMISSION"]
    require(clean, text_cols + ["qty_kg"], "clean_pattis")
    require(raw, ["row_id", "source_file", "set_aside_reason", "TXN_DATE", "VARIETY", "GRADE", "RATE",
                  "AMOUNT", "QTY", "UNIT"], "raw_pattis")

    def typed(t):
        t["txn_date"] = parse_date(t.TXN_DATE)
        t["rate"] = pd.to_numeric(t.RATE, errors="coerce")
        t["amount"] = pd.to_numeric(t.AMOUNT, errors="coerce")
        t["variety"] = t.VARIETY.str.strip().map(VARIETY)
        t["size"] = t.GRADE.str.strip().map(SIZE)
        t["rate_per_kg"] = [rate_per_kg(r, a, q) if a > 0 and q > 0 and r > 0 else None
                            for r, a, q in zip(t.rate, t.amount, t.qty_kg)]
        return t

    d = clean.copy()
    d[text_cols] = d[text_cols].fillna("")
    d = typed(d)
    d["market"] = d.MARKET.str.strip().map(MARKET)
    d["pay_date"] = parse_date(d.PAY_DATE)
    reason = pd.Series("", index=d.index)
    for label, bad in [("invalid_txn_no_or_date", (d.TXN_NO.str.strip() == "") | d.txn_date.isna()),
                       ("bad_pay_date", (d.PAY_DATE.str.strip() != "") & d.pay_date.isna()),
                       ("bad_qty_or_amount", ~((d.qty_kg > 0) & (d.amount > 0))),
                       ("unmapped_variety_or_size", d.variety.isna() | d["size"].isna()),
                       ("unmapped_market", d.market.isna())]:
        reason[(reason == "") & bad] = label

    rows = []
    for r in d[reason == ""].itertuples():
        com, fre, lab = deductions(r, r.amount, r.qty_kg)
        net = None if fre is None else r.amount - com - fre - lab
        rows.append(dict(patti_id=r.row_id, txn_no=r.TXN_NO.strip(), txn_date=r.txn_date,
                         agent=r.PARTY_NAME.strip(), market=r.market, variety=r.variety, size=r.size,
                         qty_kg=r.qty_kg, rate_per_kg=r.rate_per_kg, gross_amount=r.amount,
                         commission_total=com, freight_total=fre, labour_total=lab, net_amount=net,
                         pay_date=r.pay_date,
                         days_to_payment=None if pd.isna(r.pay_date) else (r.pay_date - r.txn_date).days))
    pattis = pd.DataFrame(rows)
    for c in ["rate_per_kg", "freight_total", "net_amount", "days_to_payment"]:
        pattis[c] = pattis[c].astype("float64")

    raw["set_aside_reason"] = raw.set_aside_reason.fillna("")
    rec = raw[raw.set_aside_reason == "member_receipt"].copy()
    rec["qty_kg"] = pd.to_numeric(rec.QTY, errors="coerce") * rec.UNIT.str.strip().map(UNIT_KG)
    rec = typed(rec)
    good = rec.rate_per_kg.notna() & rec.txn_date.notna() & rec.variety.notna() & rec["size"].notna()
    receipts = rec.loc[good, ["row_id", "txn_date", "variety", "size", "qty_kg", "rate_per_kg"]].rename(
        columns={"row_id": "receipt_id"}).reset_index(drop=True)

    invalid = dict(zip(d.row_id[reason != ""], reason[reason != ""]))
    why = raw.set_aside_reason.mask(raw.row_id.isin(invalid), raw.row_id.map(invalid))
    aside = raw.loc[why != "", ["row_id", "source_file"]].assign(reason=why[why != ""])
    acc = raw[["source_file"]].assign(outcome=why.where(why != "", "sales_row"))
    accounting = acc.groupby(["source_file", "outcome"]).size().reset_index(name="rows")
    assert accounting["rows"].sum() == len(raw), "row accounting does not reconcile"
    assert int((why == "").sum()) == len(pattis), "clean_pattis and raw_pattis do not agree"
    return pattis, receipts, aside.reset_index(drop=True), accounting


def load_prices(market_dir):
    """Week 3 public price table. Variety names are matched exactly: Agmarknet's "Delicious" is a
    separate price series from "Royal Delicious" and is not merged into it."""
    p = read_parquet(Path(market_dir) / "fact_market_prices.parquet")
    require(p, ["date", "khags_market", "variety", "modal_per_kg"], "fact_market_prices")
    p = p[p.modal_per_kg > 0]
    p = pd.DataFrame({"trade_date": p.date, "market": p.khags_market.str.strip(),
                      "variety": p.variety.str.strip(), "modal_per_kg": p.modal_per_kg})
    if p.empty:
        raise SystemExit("fact_market_prices has no usable rows")
    return p.reset_index(drop=True)
