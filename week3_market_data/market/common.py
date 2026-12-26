"""Shared helpers for the public market data (Agmarknet) step. Public data only: no personal data here."""
import hashlib, re
from pathlib import Path

import pandas as pd

MANIFEST = Path("docs/market_data_sources.csv")
RAW_DIR = Path("data/market_raw")
MAPPING = Path("config/market_name_mapping.csv")
MANIFEST_COLS = ["saved_as", "sha256", "bytes", "source", "kind", "role", "downloaded", "url", "note"]
DEFAULT_START, DEFAULT_END = "2025-12", "2026-11"

ALIASES = {
    "date": ["date", "arrival_date", "price_date", "reported_date", "trade_date"],
    "state": ["state_name", "state", "state_ut"],
    "market": ["market_name", "market", "market_center", "mandi"],
    "commodity": ["commodity_name", "commodity"],
    "variety": ["variety"],
    "grade": ["grade"],
    "min_price": ["min_price", "min_x0020_price", "minimum_price", "min_price_rs_quintal"],
    "max_price": ["max_price", "max_x0020_price", "maximum_price", "max_price_rs_quintal"],
    "modal_price": ["modal_price", "modal_x0020_price", "modal_price_rs_quintal"],
    "arrivals": ["quantity", "arrivals", "arrival", "arrivals_in_tonnes", "arrival_in_tonnes",
                 "arrivals_tonnes", "arrival_quantity", "arrivals_in_quintals", "arrivals_quintals"],
}
DATE_FORMATS = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d %b %Y", "%d-%b-%Y", "%d-%b-%y", "%d/%m/%y"]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def norm_header(h):
    return re.sub(r"[^a-z0-9]+", "_", str(h).lower()).strip("_")


def norm_name(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", str(s).lower())).strip()


def read_table(path):
    path = Path(path)
    if path.suffix.lower() in (".xlsx", ".xls"):
        try:
            return pd.read_excel(path, dtype=str).fillna("")
        except ImportError as e:
            raise SystemExit("STOP: reading Excel files needs one more package. Run: python -m pip install openpyxl") from e
    # Agmarknet portal exports put a report title above the column names
    with open(path, encoding="utf-8-sig", newline="") as f:
        head = [next(f, "") for _ in range(10)]
    skip = next((i for i, line in enumerate(head) if "market" in line.lower() and "commodity" in line.lower()), 0)
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig", skiprows=skip)


def parse_dates(series):
    out = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    s = series.astype(str).str.strip()
    for fmt in DATE_FORMATS:
        todo = out.isna() & (s != "")
        if not todo.any():
            break
        out[todo] = pd.to_datetime(s[todo], format=fmt, errors="coerce")
    return out


def to_number(series):
    return pd.to_numeric(series.astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")


def standardise(df, name="file"):
    """Rename the columns of a CEDA or Agmarknet-portal export to standard names.
    Returns (table, has_prices, has_arrivals, arrivals_unit)."""
    renamed, found = {}, {}
    for col in df.columns:
        n = norm_header(col)
        for std, options in ALIASES.items():
            if n in options and std not in found:
                found[std] = col; renamed[col] = std
    for need in ("date", "market", "commodity"):
        if need not in found:
            raise SystemExit(f"STOP: {name}: no '{need}' column found. Columns seen: {list(df.columns)}")
    out = pd.DataFrame({std: df[col] for col, std in renamed.items()})
    for std in ALIASES:
        if std not in out:
            out[std] = ""
    unit = "quintal" if "quintal" in norm_header(found.get("arrivals", "")) else "tonne"
    return out, "modal_price" in found, "arrivals" in found, unit


def load_mapping(path=MAPPING):
    m = pd.read_csv(path, dtype=str, keep_default_na=False)
    m["key"] = m["agmarknet_market"].map(norm_name)
    return m


def map_markets(df, mapping):
    """Add khags_market for the client's markets; everything else gets ''."""
    # the portal prefixes yard types, e.g. "SMY Parala"
    name = df["market"].map(norm_name).str.replace(r"^(smy|pmy|apmc) ", "", regex=True)
    state = df["state"].str.lower()
    result = pd.Series("", index=df.index)
    for _, row in mapping[mapping["use"].str.lower() == "yes"].iterrows():
        hit = name == row["key"]
        if row["state_contains"] and (state != "").any():
            hit &= state.str.contains(row["state_contains"].lower(), regex=False)
        result[hit] = row["khags_market"]
    return result


def read_manifest(path=MANIFEST):
    return pd.read_csv(path, dtype=str, keep_default_na=False) if Path(path).exists() else pd.DataFrame(columns=MANIFEST_COLS)
