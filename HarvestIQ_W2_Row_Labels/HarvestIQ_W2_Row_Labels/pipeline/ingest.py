"""Load the twelve monthly files as received and prove the counts add up.

What it does, in order:
 1. Saves each CSV untouched in the raw folder and records its SHA-256 checksum (before).
 2. Counts each file's data rows independently of the loader (header excluded).
 3. Reads every row, sets aside exact duplicates, test rows and member receipts, with a reason.
 4. Removes personal columns (mobile, village, farmer names) and writes raw_pattis.parquet.
 5. Reads the Parquet back to count the rows really loaded, and checks, for each month:
      rows in file = rows in raw table = loaded + set aside   (difference must be 0)
 6. Re-computes the checksums after loading and checks that nothing changed.
 7. Writes the load log (counts and checksums only, no personal data).
Any failed check stops the run with a clear message and a non-zero exit code.
"""
import argparse, csv, hashlib, io, re, sys, zipfile
from pathlib import Path

import duckdb
import pandas as pd

from pipeline.privacy import strip_personal

TEST_NAMES = {"test", "demo", "test entry"}
RECEIPT_TYPES = {"collection", "purchase"}
REASONS = ["exact_duplicate", "test_row", "member_receipt"]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def count_data_rows(data: bytes) -> int:
    """Rows in the file excluding the header, counted by a separate CSV reader."""
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline="")))
    return sum(1 for r in rows[1:] if len(r) > 0)


def month_of(name: str) -> str:
    m = re.search(r"(\d{4})[_-](\d{2})", name)
    return f"{m.group(1)}-{m.group(2)}" if m else Path(name).stem


def classify(df: pd.DataFrame) -> pd.Series:
    """One reason per set-aside row, applied in this order (decision log D5, D6)."""
    data_cols = [c for c in df.columns if not c.startswith("_")]
    reason = pd.Series("", index=df.index)
    reason[df.duplicated(subset=data_cols, keep="first")] = "exact_duplicate"
    test = df["PARTY_NAME"].str.strip().str.lower().isin(TEST_NAMES) & (reason == "")
    reason[test] = "test_row"
    receipt = df["TYPE"].str.strip().str.lower().isin(RECEIPT_TYPES) & (reason == "")
    reason[receipt] = "member_receipt"
    return reason


def run(zip_path, raw_dir="data/raw", out_dir="data/clean", log_dir="logs"):
    raw_dir, out_dir, log_dir = Path(raw_dir), Path(out_dir), Path(log_dir)
    for d in (raw_dir, out_dir, log_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. keep an untouched copy of every file and record the checksum before loading
    files = {}
    with zipfile.ZipFile(zip_path) as z:
        for name in sorted(n for n in z.namelist() if n.lower().endswith(".csv")):
            data = z.read(name)
            target = raw_dir / Path(name).name
            if target.exists() and sha256(target.read_bytes()) != sha256(data):
                raise SystemExit(f"STOP: raw file {target.name} on disk differs from the file in the zip.")
            target.write_bytes(data)
            files[target.name] = {"path": target, "month": month_of(name),
                                  "before": sha256(data), "rows_in_file": count_data_rows(data)}
    if not files:
        raise SystemExit("STOP: no CSV files found in the zip.")

    # 2-3. read every row exactly as text, then decide loaded or set aside
    frames = []
    for name, info in files.items():
        df = pd.read_csv(info["path"], dtype=str, encoding="utf-8-sig", keep_default_na=False)
        df.insert(0, "_source_file", name)
        df.insert(1, "_source_row", range(1, len(df) + 1))
        frames.append(df)
    all_rows = pd.concat(frames, ignore_index=True)
    all_rows["_row_id"] = all_rows["_source_file"].str.replace(r"\.csv$", "", regex=True) + ":" + all_rows["_source_row"].astype(str)
    data_cols = [c for c in all_rows.columns if not c.startswith("_")]
    first_copy = all_rows.groupby(data_cols, sort=False)["_row_id"].transform("first")
    all_rows["_reason"] = classify(all_rows)
    all_rows["_duplicate_of"] = first_copy.where(all_rows["_reason"] == "exact_duplicate", "")

    # 4. drop personal data, add row_id and status, write Parquet
    clean, privacy_report = strip_personal(all_rows.drop(columns=["_reason", "_row_id", "_duplicate_of"]))
    clean["row_id"] = all_rows["_row_id"]
    clean["duplicate_of"] = all_rows["_duplicate_of"]
    clean["status"] = all_rows["_reason"].map(lambda r: "set_aside" if r else "loaded")
    clean["set_aside_reason"] = all_rows["_reason"]
    clean = clean.rename(columns={"_source_file": "source_file", "_source_row": "source_row"})
    parquet = out_dir / "raw_pattis.parquet"
    con = duckdb.connect()
    con.register("clean", clean)
    con.execute(f"COPY (SELECT * FROM clean) TO '{parquet.as_posix()}' (FORMAT PARQUET)")

    # 5. read it back and reconcile each month
    back = con.execute(
        "SELECT source_file, COUNT(*) AS n, "
        "SUM(CASE WHEN status='loaded' THEN 1 ELSE 0 END) AS loaded, "
        + ", ".join(f"SUM(CASE WHEN set_aside_reason='{r}' THEN 1 ELSE 0 END) AS {r}" for r in REASONS)
        + f" FROM read_parquet('{parquet.as_posix()}') GROUP BY source_file"
    ).df().set_index("source_file")

    # 6. checksums after loading
    log, problems = [], []
    for name, info in files.items():
        after = sha256(info["path"].read_bytes())
        b = back.loc[name]
        aside = int(sum(b[r] for r in REASONS))
        row = {"month": info["month"], "file": name, "rows_in_file": info["rows_in_file"],
               "rows_in_raw_table": int(b["n"]), "loaded": int(b["loaded"]), "set_aside": aside,
               **{r: int(b[r]) for r in REASONS},
               "difference": info["rows_in_file"] - int(b["loaded"]) - aside,
               "checksum_before": info["before"], "checksum_after": after,
               "checksum_match": info["before"] == after}
        log.append(row)
        if row["rows_in_raw_table"] != row["rows_in_file"]:
            problems.append(f"{name}: file has {row['rows_in_file']} rows but {row['rows_in_raw_table']} reached the raw table")
        if row["difference"] != 0:
            problems.append(f"{name}: loaded + set aside differs from the file by {row['difference']} rows")
        if not row["checksum_match"]:
            problems.append(f"{name}: checksum changed during loading")

    # 7. write the log (counts and checksums only)
    log_df = pd.DataFrame(log)
    log_df.to_csv(log_dir / "load_log.csv", index=False)
    (raw_dir / "checksums.sha256").write_text("".join(f"{r['checksum_before']}  {r['file']}\n" for r in log))
    total = log_df[["rows_in_file", "rows_in_raw_table", "loaded", "set_aside", *REASONS, "difference"]].sum()
    lines = ["# Load log", "", f"Source: {Path(zip_path).name}", "",
             "| Month | Rows in file | In raw table | Loaded | Set aside | Difference | Checksum |", "|---|---|---|---|---|---|---|"]
    lines += [f"| {r['month']} | {r['rows_in_file']} | {r['rows_in_raw_table']} | {r['loaded']} | {r['set_aside']} | "
              f"{r['difference']} | {'match' if r['checksum_match'] else 'CHANGED'} |" for r in log]
    lines += [f"| **Total** | **{total['rows_in_file']}** | **{total['rows_in_raw_table']}** | **{total['loaded']}** | "
              f"**{total['set_aside']}** | **{total['difference']}** | |", "",
              "Set aside by reason: " + ", ".join(f"{r} {int(total[r])}" for r in REASONS),
              "", "Personal data removed (counts): " + ", ".join(f"{k} {v}" for k, v in privacy_report.items())]
    (log_dir / "load_log.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if problems:
        print("\nLOAD CHECK FAILED:\n  " + "\n  ".join(problems))
        sys.exit(1)
    print("\nAll checks passed: counts reconcile for every month and checksums match.")
    return log_df


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zip", required=True, help="path to KHAGS_apple_pattis_Dec25_Nov26.zip")
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="data/clean")
    ap.add_argument("--logs", default="logs")
    a = ap.parse_args()
    run(a.zip, a.raw, a.out, a.logs)
