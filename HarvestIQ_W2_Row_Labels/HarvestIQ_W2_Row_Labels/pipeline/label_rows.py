"""Label every row: loaded, loaded_with_correction or set_aside (with a written reason).

Steps (counts are printed with the SQL in sql/status_counts.sql):
 1. Add a status column to the raw table with a default value of blank. Count: blank = total rows.
 2. Set aside rows that cannot be used (reasons from the loader, plus unreadable dates).
 3. For the remaining rows, apply the stated correction rules (below) and record each change.
 4. Count again: blank = 0 and the three labels add up to the total.
Writes raw_pattis.parquet (status), set_aside.parquet (written reason per row), corrections.parquet
and logs/status_log.md. A failed check stops the run. Nothing in the outputs contains personal data.
"""
import argparse, sys
from pathlib import Path

import duckdb
import pandas as pd

LABELS = ["loaded", "loaded_with_correction", "set_aside"]
QUERY = Path(__file__).resolve().parent.parent / "sql" / "status_counts.sql"

# reason code -> (written reason text, rule). Texts are generic: no names, numbers or villages.
REASONS = {
    "exact_duplicate": ("Exact duplicate: every column is identical to an earlier row, which is the copy kept", "D6"),
    "test_row": ("Test or demo entry: the party name is TEST, Demo or test entry", "D6"),
    "member_receipt": ("Member receipt: a Collection or Purchase row, which is not a sale", "D5"),
    "unreadable_date": ("Unreadable date: TXN_DATE does not match any accepted format", "BRD R3"),
}

# Stated correction rules: (field, rule id, reason, mapping from the value as received to the standard value)
CORRECTIONS = [
    ("MARKET", "D8", "Market name standardised", {"Delhi Azadpur": "Azadpur", "Shimla (Bhattakufar)": "Bhattakufar"}),
    ("GRADE", "D7", "Size grade standardised (EL, XL and Extra Large are one size)",
     {"EL": "XL", "Extra Large": "XL"}),
    ("GRADE", "SIZE-MAP", "Size grade written in full or misspelt, standardised to the size code",
     {"Large": "L", "Medium": "M", "Small": "S", "Extra Small": "ES", "Pitto": "Pittu"}),
    ("VARIETY", "A6", "Variety name standardised (assumption A6, to be confirmed by the client)",
     {"Royal": "Royal Delicious", "RD": "Royal Delicious", "Delicious": "Royal Delicious",
      "RG": "Red Gold", "Galla": "Gala", "Royal Gala": "Gala",
      "Granny": "Granny Smith", "GS": "Granny Smith"}),
]
DATE_FORMATS = ["%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%b-%y"]


def readable_date(text):
    return any(pd.notna(pd.to_datetime(text, format=f, errors="coerce")) for f in DATE_FORMATS)


def counts(con, label):
    rows = con.execute(QUERY.read_text()).fetchall()
    return rows, [f"{label}: " + ", ".join(f"{s} {n}" for s, n in rows)]


def run(out_dir="data/clean", log_dir="logs", sql_dir="sql"):
    out_dir, log_dir = Path(out_dir), Path(log_dir)
    raw_path = out_dir / "raw_pattis.parquet"
    con = duckdb.connect()
    df = con.execute(f"SELECT * FROM read_parquet('{raw_path.as_posix()}')").df()
    total = len(df)
    lines = ["# Row status log", ""]

    # 1. status column with a default of blank
    df["status"] = ""
    con.register("t", df)
    con.execute("CREATE OR REPLACE VIEW raw_pattis AS SELECT * FROM t")
    before, text = counts(con, "Before labelling")
    lines += text
    if dict(before) != {"(blank)": total}:
        sys.exit("STOP: the blank count before labelling does not equal the total rows.")

    # 2. set-aside rows: reasons from the loader, plus unreadable dates
    reason = df["set_aside_reason"].copy()
    bad_date = (reason == "") & ~df["TXN_DATE"].map(readable_date)
    reason[bad_date] = "unreadable_date"
    aside = reason != ""

    # 3. corrections on the rows that stay
    recs = []
    for field, rule, why, mapping in CORRECTIONS:
        hit = ~aside & df[field].isin(mapping)
        for rid, old in zip(df.loc[hit, "row_id"], df.loc[hit, field]):
            recs.append({"row_id": rid, "field": field, "original_value": old, "new_value": mapping[old],
                         "rule_id": rule, "reason": why})
    corrections = pd.DataFrame(recs, columns=["row_id", "field", "original_value", "new_value", "rule_id", "reason"])
    corrected = df["row_id"].isin(corrections["row_id"]) & ~aside

    df["status"] = "loaded"
    df.loc[corrected, "status"] = "loaded_with_correction"
    df.loc[aside, "status"] = "set_aside"
    df["set_aside_reason"] = reason

    set_aside = df.loc[aside, ["row_id", "source_file", "source_row", "set_aside_reason", "duplicate_of"]].copy()
    set_aside = set_aside.rename(columns={"set_aside_reason": "reason_code"})
    set_aside["reason_text"] = set_aside["reason_code"].map(lambda c: REASONS[c][0])
    set_aside["rule_id"] = set_aside["reason_code"].map(lambda c: REASONS[c][1])

    # write the tables
    con.register("t", df); con.register("sa", set_aside); con.register("co", corrections)
    for name, view in [("raw_pattis", "t"), ("set_aside", "sa"), ("corrections", "co")]:
        con.execute(f"COPY (SELECT * FROM {view}) TO '{(out_dir / (name + '.parquet')).as_posix()}' (FORMAT PARQUET)")

    # 4. count again and check
    after, text = counts(con, "After labelling")
    lines += text
    got = dict(after)
    problems = []
    if got.get("(blank)", 0) != 0:
        problems.append("some rows still have a blank status")
    if sum(got.get(l, 0) for l in LABELS) != total:
        problems.append("the three labels do not add up to the total row count")
    if df["row_id"].duplicated().any():
        problems.append("a row id appears more than once")
    if (set_aside["reason_text"].str.strip() == "").any() or len(set_aside) != got.get("set_aside", 0):
        problems.append("a set-aside row has no written reason, or the set-aside table does not match the status count")
    if set(corrections["row_id"]) != set(df.loc[df["status"] == "loaded_with_correction", "row_id"]):
        problems.append("loaded_with_correction rows and the corrections table do not match")

    by_reason = set_aside["reason_code"].value_counts().to_dict()
    by_rule = corrections.groupby(["field", "rule_id"]).size().to_dict()
    lines += ["", f"Total rows: {total}. Labels add up: "
              f"{sum(got.get(l, 0) for l in LABELS)} = {total}, blank = {got.get('(blank)', 0)}.", "",
              "| Reason code | Rows | Written reason | Rule |", "|---|---|---|---|"]
    lines += [f"| {c} | {n} | {REASONS[c][0]} | {REASONS[c][1]} |" for c, n in sorted(by_reason.items())]
    lines += ["", f"Corrections: {len(corrections)} changes on {corrected.sum()} rows.", "",
              "| Field | Rule | Changes |", "|---|---|---|"]
    lines += [f"| {f} | {r} | {n} |" for (f, r), n in sorted(by_rule.items())]
    lines += ["", "Dates in four formats are parsed, not counted as corrections; an unreadable date is set aside."]
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "status_log.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if problems:
        print("\nLABEL CHECK FAILED:\n  " + "\n  ".join(problems))
        sys.exit(1)
    print("\nAll checks passed: every row has exactly one label, every set-aside row has a written reason.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/clean")
    ap.add_argument("--logs", default="logs")
    a = ap.parse_args()
    run(a.out, a.logs)
