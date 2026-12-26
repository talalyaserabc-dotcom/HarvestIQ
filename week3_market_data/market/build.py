"""Check the registered public downloads and build the market tables.

    python -m market.build

Reads docs/market_data_sources.csv, verifies every raw file against its checksum, keeps only apple at the
client's markets (config/market_name_mapping.csv), and checks:
  - the date range starts and ends in the same months as the transaction files, and all twelve months are present;
  - prices and arrivals exist for every month; prices are positive and min <= modal <= max (Rs per quintal);
  - one price row per market, variety, grade and day; no conflicting duplicates.
Writes data/market/fact_market_prices.parquet, fact_market_arrivals.parquet, missing_days.csv and
docs/market_data_log.md. Days with no data are listed, never filled. A failed check stops with a message.
"""
import argparse, re, sys
from pathlib import Path

import duckdb
import pandas as pd

from market import common as c

ROLE_RANK = {"main": 0, "fill": 1}
QUINTAL_RANGE = (500, 100000)        # a median modal price outside this range suggests the unit is not Rs per quintal


def transaction_months(parquet="data/clean/raw_pattis.parquet"):
    p = Path(parquet)
    if p.exists():
        files = duckdb.sql(f"SELECT DISTINCT source_file FROM read_parquet('{p.as_posix()}')").df()["source_file"]
        months = sorted({f"{m.group(1)}-{m.group(2)}" for f in files if (m := re.search(r"(\d{4})_(\d{2})", f))})
        if months:
            return months[0], months[-1], "the transaction files"
    return c.DEFAULT_START, c.DEFAULT_END, "the default (December 2025 to November 2026)"


def build(manifest=c.MANIFEST, mapping=c.MAPPING, out_dir="data/market", docs_dir="docs", start=None, end=None):
    out_dir, docs_dir = Path(out_dir), Path(docs_dir)
    src = c.read_manifest(manifest)
    if src.empty:
        sys.exit("STOP: no downloads registered yet. Run python -m market.register first.")
    s_start, s_end, where = transaction_months()
    start, end = start or s_start, end or s_end
    months = [str(m) for m in pd.period_range(start, end, freq="M")]
    problems, notes = [], []

    # 1. raw files unchanged since registration (before loading)
    for _, r in src.iterrows():
        p = Path(r["saved_as"])
        if not p.exists():
            problems.append(f"{p.name}: the raw file is missing")
        elif c.sha256_file(p) != r["sha256"]:
            problems.append(f"{p.name}: the raw file has changed since it was registered")
    if problems:
        return finish(problems, ["Raw files changed or missing; nothing was loaded."], docs_dir)

    # 2. load every file and keep apple at the client's markets
    mp = c.load_mapping(mapping)
    frames, unused, file_rows = [], set(), []
    for _, r in src.iterrows():
        raw = c.read_table(r["saved_as"])
        t, has_price, has_arr, unit = c.standardise(raw, Path(r["saved_as"]).name)
        t["date"] = c.parse_dates(t["date"])
        for col in ("min_price", "max_price", "modal_price"):
            t[col] = c.to_number(t[col])
        t["arrivals"] = c.to_number(t["arrivals"])
        t["arrivals_tonnes"] = t["arrivals"] if unit == "tonne" else t["arrivals"] / 10      # 1 tonne = 10 quintals
        apple = t["commodity"].map(c.norm_name) == "apple"
        t["khags_market"] = c.map_markets(t, mp)
        unused |= set(t.loc[apple & (t["khags_market"] == "") & t["state"].str.lower().str.contains("himachal"), "market"])
        keep = apple & (t["khags_market"] != "")
        t = t[keep].copy()
        t["source"], t["file"], t["rank"] = r["source"], Path(r["saved_as"]).name, ROLE_RANK.get(r["role"], 0)
        t["has_price"], t["has_arr"] = has_price, has_arr
        frames.append(t)
        file_rows.append((Path(r["saved_as"]).name, r["source"], r["kind"], r["role"], r["downloaded"], r["sha256"],
                          len(raw), len(t)))
    allr = pd.concat(frames, ignore_index=True)
    bad_dates = int(allr["date"].isna().sum())
    if bad_dates:
        problems.append(f"{bad_dates} apple rows at the client's markets have a date that cannot be read")
    allr = allr[allr["date"].notna()]

    prices = allr[allr["has_price"] & allr["modal_price"].notna()].copy()
    arr = allr[allr["has_arr"] & allr["arrivals_tonnes"].notna()].copy()
    not_reported = int((allr["has_price"] & allr["modal_price"].isna()).sum())

    # 3. duplicates: exact repeats dropped and counted; conflicts inside one file stop the run; overlaps follow the role order
    pk, ak = ["khags_market", "date", "variety", "grade"], ["khags_market", "date"]
    pv = ["min_price", "max_price", "modal_price"]
    def dedupe(df, key, vals):
        n0 = len(df)
        df = df.drop_duplicates(subset=key + vals + ["file"])
        exact = n0 - len(df)
        conflict = int((df.groupby(key + ["file"]).size() > 1).sum())
        df = df.sort_values(["rank", "file"]).drop_duplicates(subset=key, keep="first")
        return df, exact, conflict, (n0 - exact) - len(df)
    prices, p_exact, p_conf, p_overlap = dedupe(prices, pk, pv)
    arr, a_exact, a_conf, a_overlap = dedupe(arr, ak, ["arrivals_tonnes"])
    if p_conf:
        problems.append(f"{p_conf} market-variety-grade-days have two different prices in the same file")
    if a_conf:
        problems.append(f"{a_conf} market-days have two different arrival values in the same file")

    # 4. range and months
    both = pd.concat([prices["date"], arr["date"]])
    if both.empty:
        problems.append("no apple rows were found for Azadpur, Parala or Bhattakufar in the registered files")
    else:
        lo, hi = both.min().strftime("%Y-%m"), both.max().strftime("%Y-%m")
        if lo != start:
            problems.append(f"the data starts in {lo}, not {start} (the first month of the transaction files)")
        if hi != end:
            problems.append(f"the data ends in {hi}, not {end} (the last month of the transaction files). "
                            f"If the main source is late, add the latest weeks from the Agmarknet portal as a 'fill' file")
    pm, am = set(prices["date"].dt.strftime("%Y-%m")), set(arr["date"].dt.strftime("%Y-%m"))
    for kind, have in (("prices", pm), ("arrivals", am)):
        missing = [m for m in months if m not in have]
        if missing:
            problems.append(f"no {kind} at any client market in: {', '.join(missing)}")
    wanted = mp[mp["use"].str.lower() == "yes"]["khags_market"]
    for m in wanted:
        if m not in set(prices["khags_market"]) | set(arr["khags_market"]):
            problems.append(f"no apple rows at all for {m}: check the market name or the state chosen at download")

    # 5. quality
    if len(prices):
        if int(((prices[pv] <= 0).any(axis=1)).sum()):
            problems.append(f"{int((prices[pv] <= 0).any(axis=1).sum())} price rows have a price of zero or less")
        order = int(((prices["min_price"] > prices["modal_price"]) | (prices["modal_price"] > prices["max_price"])).sum())
        if order:
            problems.append(f"{order} price rows break min <= modal <= max")
        for m, med in prices.groupby("khags_market")["modal_price"].median().items():
            if not QUINTAL_RANGE[0] <= med <= QUINTAL_RANGE[1]:
                problems.append(f"{m}: the median modal price is {med:,.0f}, which does not look like Rs per quintal")
    if len(arr) and int((arr["arrivals_tonnes"] < 0).sum()):
        problems.append(f"{int((arr['arrivals_tonnes'] < 0).sum())} arrival rows are negative")

    # 6. coverage and missing days (listed, never filled)
    mk = sorted(set(prices["khags_market"]) | set(arr["khags_market"]))
    days = pd.date_range(f"{start}-01", pd.Period(end, "M").end_time.normalize())
    pset = set(zip(prices["khags_market"], prices["date"])); aset = set(zip(arr["khags_market"], arr["date"]))
    missing = pd.DataFrame([(m, d.date(), (m, d) not in pset, (m, d) not in aset) for m in mk for d in days],
                           columns=["market", "date", "missing_price", "missing_arrival"])
    missing = missing[missing["missing_price"] | missing["missing_arrival"]]
    cov = []
    pm_col, am_col = prices["date"].dt.strftime("%Y-%m"), arr["date"].dt.strftime("%Y-%m")
    for m in mk:
        for mo in months:
            cov.append((m, mo, prices[(prices["khags_market"] == m) & (pm_col == mo)]["date"].nunique(),
                        arr[(arr["khags_market"] == m) & (am_col == mo)]["date"].nunique()))
    cov = pd.DataFrame(cov, columns=["market", "month", "price_days", "arrival_days"])

    # 7. outputs (only when every check passed)
    if not problems:
        out_dir.mkdir(parents=True, exist_ok=True)
        fp = prices.rename(columns={"market": "market_agmarknet", "min_price": "min_per_qtl", "max_price": "max_per_qtl",
                                    "modal_price": "modal_per_qtl"})
        for k in ("min", "max", "modal"):
            fp[f"{k}_per_kg"] = fp[f"{k}_per_qtl"] / 100
        fp["week_start"] = fp["date"] - pd.to_timedelta(fp["date"].dt.day_of_week, unit="D")
        fp = fp[["date", "week_start", "khags_market", "market_agmarknet", "state", "variety", "grade", "min_per_qtl",
                 "max_per_qtl", "modal_per_qtl", "min_per_kg", "max_per_kg", "modal_per_kg", "source", "file"]]
        fa = arr.rename(columns={"market": "market_agmarknet"})
        fa["arrivals_quintals"], fa["arrivals_kg"] = fa["arrivals_tonnes"] * 10, fa["arrivals_tonnes"] * 1000
        fa["week_start"] = fa["date"] - pd.to_timedelta(fa["date"].dt.day_of_week, unit="D")
        fa = fa[["date", "week_start", "khags_market", "market_agmarknet", "arrivals_tonnes", "arrivals_quintals",
                 "arrivals_kg", "source", "file"]]
        con = duckdb.connect()
        con.register("fp", fp); con.register("fa", fa)
        for name, v in (("fact_market_prices", "fp"), ("fact_market_arrivals", "fa")):
            con.execute(f"COPY (SELECT * FROM {v} ORDER BY khags_market, date) TO '{(out_dir / (name + '.parquet')).as_posix()}' (FORMAT PARQUET)")
        missing.to_csv(out_dir / "missing_days.csv", index=False)

    # 8. raw files unchanged after loading
    after_ok = all(c.sha256_file(r["saved_as"]) == r["sha256"] for _, r in src.iterrows())
    if not after_ok:
        problems.append("a raw file changed while loading")

    # 9. the log (public data only)
    L = ["# Public market data log (Agmarknet, apple)", "",
         f"Period checked: {start} to {end} ({len(months)} months), taken from {where}.",
         "Markets: Azadpur, Parala, Bhattakufar. Prices in Rs per quintal; arrivals converted to kg.", "",
         "## Raw downloads (kept unchanged, checksums recorded)", "",
         "| File | Source | Kind | Role | Downloaded | Rows in file | Apple rows at client markets | SHA-256 |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {f} | {s} | {k} | {r} | {d} | {n} | {kept} | {h[:16]}... |" for f, s, k, r, d, h, n, kept in file_rows]
    L += ["", f"Checksums before and after loading: {'match' if after_ok else 'DO NOT MATCH'}.", "",
          "## Rows", "",
          f"- Price rows used: {len(prices)} (exact repeats dropped: {p_exact}; overlap between sources dropped: {p_overlap}; price not reported: {not_reported}).",
          f"- Arrival rows used: {len(arr)} (exact repeats dropped: {a_exact}; overlap between sources dropped: {a_overlap}).",
          "- The source of every row is stored in the `source` and `file` columns of the output tables.", "",
          "## Days with data, by market and month", "", "| Market | " + " | ".join(m[2:] for m in months) + " |",
          "|---|" + "---|" * len(months)]
    for m in mk:
        cells = []
        for mo in months:
            r = cov[(cov["market"] == m) & (cov["month"] == mo)].iloc[0]
            cells.append(f"{r['price_days']}p/{r['arrival_days']}a")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    L += ["", "p = days with a price, a = days with arrivals. A 0 means the market reported nothing that month (listed, not filled).", "",
          "## Missing days (listed in missing_days.csv)", "", "| Market | Days in period | No price | No arrivals |", "|---|---|---|---|"]
    for m in mk:
        sub = missing[missing["market"] == m]
        L.append(f"| {m} | {len(days)} | {int(sub['missing_price'].sum())} | {int(sub['missing_arrival'].sum())} |")
    if unused:
        L += ["", "Other Himachal Pradesh apple markets found in the files and not used: " + ", ".join(sorted(unused)) +
              ". Only the markets in config/market_name_mapping.csv are used."]
    return finish(problems, L, docs_dir, extra=len(prices))


def finish(problems, lines, docs_dir, extra=0):
    docs_dir = Path(docs_dir); docs_dir.mkdir(parents=True, exist_ok=True)
    verdict = ["", "## Result", ""]
    if problems:
        verdict += ["**FAILED.** " + str(len(problems)) + " problem(s):", ""] + [f"- {p}" for p in problems]
    else:
        verdict += ["**All checks passed:** every month from the first to the last is covered, prices and arrivals are present "
                    "for the client's markets, prices are positive with min <= modal <= max, raw files are unchanged."]
    text = "\n".join(lines + verdict) + "\n"
    (docs_dir / "market_data_log.md").write_text(text)
    print(text)
    if problems:
        sys.exit(1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", default=None, help="first month, YYYY-MM (default: the transaction files)")
    ap.add_argument("--end", default=None, help="last month, YYYY-MM (default: the transaction files)")
    a = ap.parse_args(argv)
    build(start=a.start, end=a.end)


if __name__ == "__main__":
    main()
