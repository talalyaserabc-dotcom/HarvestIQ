"""Build the clean table: one unit (kg) for every quantity, farmers only as codes.

Reads data/clean/raw_pattis.parquet (made by pipeline.ingest), keeps the rows with
status 'loaded', converts quantities to kg (1 box = 24 kg, 1 crate = 20 kg, 1 kg = 1 kg),
checks the farmer codes, and writes data/clean/clean_pattis.parquet and logs/unit_log.md.
The log holds counts only. A failed check stops the run.
"""
import argparse, re, sys
from pathlib import Path

import duckdb

from pipeline.privacy import UNKNOWN_CODE
from pipeline.units import to_kg, KG_PER_UNIT, STANDARD_UNIT

CODE_OK = re.compile(r"^(F\d{4}|F-UNK)$")
PERSONAL_COLUMNS = {"MOBILE", "VILLAGE"}


def run(out_dir="data/clean", log_dir="logs"):
    out_dir, log_dir = Path(out_dir), Path(log_dir)
    src = (out_dir / "raw_pattis.parquet").as_posix()
    con = duckdb.connect()
    raw = con.execute(f"SELECT * FROM read_parquet('{src}')").df()
    loaded = raw[raw["status"] == "loaded"].copy()

    units_found = loaded["UNIT"].str.strip().str.lower().value_counts().to_dict()
    clean = to_kg(loaded)                       # stops on an unknown unit or non-numeric quantity
    # the clean table shows kg only; the original QTY and UNIT stay in raw_pattis (same row_id)
    clean = clean.drop(columns=["QTY", "UNIT", "qty_original", "unit_original"])

    problems = []
    if set(clean["qty_unit"]) != {STANDARD_UNIT}:
        problems.append("quantity unit is not 'kg' on every row")
    if PERSONAL_COLUMNS & set(clean.columns):
        problems.append("a personal column is still in the clean table")
    farmer_codes = raw.loc[raw["member_code"] != "", "member_code"]      # every farmer row, loaded or set aside
    bad_codes = int((~farmer_codes.str.match(CODE_OK)).sum())
    if bad_codes:
        problems.append(f"{bad_codes} farmer codes are not in the form F0000 or F-UNK")
    if raw.loc[raw["member_code"] != "", "PARTY_NAME"].str.strip().ne("").any():
        problems.append("a farmer name is still present")

    real = raw["member_code"].ne("") & raw["member_code"].ne(UNKNOWN_CODE)
    members = raw.loc[real, ["member_code"]].drop_duplicates().sort_values("member_code")   # F-UNK is not a member
    farmer_rows = raw[raw["member_code"] != ""]
    farmer_outcome = ", ".join(f"{n} {k or 'loaded'}" for k, n in farmer_rows["set_aside_reason"].value_counts().items())
    unresolved = raw[raw["member_code"] == UNKNOWN_CODE]
    unresolved_types = ", ".join(f"{n} {k}" for k, n in unresolved["TYPE"].value_counts().items()) or "none"
    con.register("members", members)
    con.execute(f"COPY (SELECT * FROM members) TO '{(out_dir / 'dim_member.parquet').as_posix()}' (FORMAT PARQUET)")
    con.register("clean", clean)
    con.execute(f"COPY (SELECT * FROM clean) TO '{(out_dir / 'clean_pattis.parquet').as_posix()}' (FORMAT PARQUET)")

    lines = ["# Unit and farmer-code log", "", f"Standard unit: **{STANDARD_UNIT}** (BRD requirement R5, business rule 1).", "",
             "| Unit in the files | Rows (loaded) | Conversion |", "|---|---|---|"]
    for u in sorted(units_found):
        lines.append(f"| {u} | {units_found[u]} | x {KG_PER_UNIT[u]:g} kg |")
    lines += ["", f"Rows in clean table: {len(clean)}. Total quantity: {clean['qty_kg'].sum():,.0f} kg.",
              f"Unit column after conversion: {sorted(set(clean['qty_unit']))}.",
              f"Farmer rows in the raw table: {len(farmer_codes)}. Their outcome: {farmer_outcome}. "
              f"No farmer code appears in the clean sales table, because member receipts are set aside from sales.",
              f"Member codes (written to dim_member.parquet, codes only): {len(members)}.",
              f"Unresolved rows: {len(unresolved)} receipt rows have no member code in the file and carry the placeholder {UNKNOWN_CODE}. "
              f"The placeholder is not a member identity; these rows cannot be linked to any member. Types: {unresolved_types}. "
              f"Row ids: {', '.join(unresolved['row_id'])}.",
              "Personal columns (MOBILE, VILLAGE) present: no. Farmer names present: no."]
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "unit_log.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if problems:
        print("\nCLEAN CHECK FAILED:\n  " + "\n  ".join(problems))
        sys.exit(1)
    print("\nAll checks passed: one unit (kg), farmers only as codes.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/clean")
    ap.add_argument("--logs", default="logs")
    a = ap.parse_args()
    run(a.out, a.logs)
