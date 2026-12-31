"""Compute every measure. Usage: python measures/run_measures.py"""
import argparse, re, sys
import pandas as pd
from pathlib import Path
import duckdb
import load

HERE = Path(__file__).resolve().parent
def compute(con):
    files = sorted((HERE / "sql").glob("*.sql"))  # 00_base runs first
    for f in files:
        con.execute(f.read_text(encoding="utf-8"))
    return [r[0] for r in con.execute(
        "SELECT table_name FROM duckdb_tables() WHERE regexp_matches(table_name, '^(r|t)[0-9]') ORDER BY 1"
    ).fetchall()]


def null_columns(con, table):
    cols = [r[0] for r in con.execute(f'DESCRIBE "{table}"').fetchall()]
    return [c for c in cols if con.execute(f'SELECT COUNT(*) FROM "{table}" WHERE "{c}" IS NULL').fetchone()[0]]


def personal_data_hits(raw_dir, out_dir):
    """Counts farmer names, phone numbers and villages from the raw files that appear in the outputs."""
    d = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False, encoding="utf-8-sig")
                   for f in sorted(Path(raw_dir).glob("*.csv"))], ignore_index=True)
    member = d.TYPE.str.strip().isin(["Collection", "Purchase"])
    # Agent business names may contain a village or surname; they are allowed (design 6.3).
    agents = {a.strip().lower() for a in d[~member].PARTY_NAME if a.strip()}
    secrets = {v.strip().lower() for col in (d.MOBILE, d.VILLAGE, d[member].PARTY_NAME)
               for v in col if len(v.strip()) >= 4} - agents
    pattern = re.compile(r"\b(" + "|".join(map(re.escape, sorted(secrets))) + r")\b")
    hits = 0
    for f in out_dir.glob("*.csv"):
        text = f.read_text(encoding="utf-8").lower()
        for agent in sorted(agents, key=len, reverse=True):
            text = text.replace(agent, "")
        hits += len(pattern.findall(text))
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--clean", default="data/clean", help="week 2 folder with clean_pattis and raw_pattis")
    ap.add_argument("--market", default="data/market", help="week 3 folder with fact_market_prices")
    ap.add_argument("--raw", default="data/raw", help="raw client CSVs, used only for the personal data scan")
    ap.add_argument("--out", default="data/measures")
    ap.add_argument("--report", default="docs/measure_row_counts.md")
    a = ap.parse_args()

    pattis, receipts, aside, accounting = load.build(a.clean)
    prices = load.load_prices(a.market)

    con = duckdb.connect()
    for name, df in [("fact_pattis", pattis), ("fact_receipts", receipts), ("market_prices", prices)]:
        con.register("tmp", df)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp")
        con.unregister("tmp")
    tables = compute(con)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    report, failed = [], []
    for t in tables:
        n = con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        nulls = null_columns(con, t)
        if nulls:
            status = "FAIL empty values in " + " ".join(nulls)
            failed.append(t)
        elif n == 0 and not t.endswith(("_unmatched", "_excluded", "_unpaid")):
            status = "FAIL no rows"
            failed.append(t)
        else:
            status = "OK"
        report.append((t, n, status))
        con.execute(f"COPY (SELECT * FROM \"{t}\" ORDER BY ALL) TO '{(out / (t + '.csv')).as_posix()}' (HEADER)")
    accounting.to_csv(out / "row_accounting.csv", index=False)
    aside.to_csv(out / "set_aside.csv", index=False)

    lines = ["# Measure result tables: row counts", "", "| Table | Rows | Status |", "|---|---|---|"]
    lines += [f"| {t} | {n} | {s} |" for t, n, s in report]
    lines += ["", "## Public price coverage (priced sales rows)", "", "| Market | Variety | Sales rows | With public price |",
              "|---|---|---|---|"]
    lines += [f"| {m} | {v} | {n} | {k} |" for m, v, n, k in con.execute(
        "SELECT market, variety, COUNT(*), COUNT(b.patti_id) FROM priced s LEFT JOIN benchmark b USING (patti_id) "
        "GROUP BY ALL ORDER BY ALL").fetchall()]
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text("\n".join(lines) + "\n", encoding="utf-8")

    for t, n, s in report:
        print(f"{t:28}{n:7}  {s}")
    if list(Path(a.raw).glob("*.csv")):
        hits = personal_data_hits(a.raw, out)
        print(f"Personal data scan matches: {hits}")
    else:
        hits = 0
        print(f"Personal data scan SKIPPED: no CSV files in {a.raw}")
    if failed or hits:
        sys.exit("FAILED: see the lines above")
    print("ALL MEASURES COMPUTED")


if __name__ == "__main__":
    main()
