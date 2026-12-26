"""Register a public data download: keep it unchanged, record where it came from.

    python -m market.register --file "C:\\path\\apple_prices.csv" --source CEDA --kind price --url https://agmarknet.ceda.ashoka.edu.in

Copies the file, byte for byte, into data/market_raw/ with the download date in the name, calculates its
SHA-256 checksum, and adds a row to docs/market_data_sources.csv (source, kind, role, date, url, note).
Never open and re-save a download in Excel: that changes dates and numbers.
"""
import argparse, shutil, sys
from datetime import date
from pathlib import Path
import re

import pandas as pd

from market import common as c


def register(file, source, kind, role="main", url="", note="", downloaded=None, raw_dir=c.RAW_DIR, manifest=c.MANIFEST):
    file, raw_dir, manifest = Path(file), Path(raw_dir), Path(manifest)
    if not file.exists():
        raise SystemExit(f"STOP: file not found: {file}")
    if kind not in ("price", "arrival", "price_and_arrival"):
        raise SystemExit("STOP: --kind must be price, arrival or price_and_arrival")
    downloaded = downloaded or date.today().isoformat()
    slug = re.sub(r"[^A-Za-z0-9]+", "_", source).strip("_").lower()
    target = raw_dir / f"{slug}_{kind}_{file.stem}_downloaded_{downloaded}{file.suffix.lower()}"
    raw_dir.mkdir(parents=True, exist_ok=True)
    digest = c.sha256_file(file)
    if target.exists() and c.sha256_file(target) != digest:
        raise SystemExit(f"STOP: {target.name} already exists with different content. Not overwriting.")
    if not target.exists():
        shutil.copyfile(file, target)

    table, has_price, has_arrival, _ = c.standardise(c.read_table(target), target.name)   # the stored copy is only read
    dates = c.parse_dates(table["date"])
    row = {"saved_as": target.as_posix(), "sha256": digest, "bytes": str(target.stat().st_size), "source": source,
           "kind": kind, "role": role, "downloaded": downloaded, "url": url, "note": note}
    m = c.read_manifest(manifest)
    m = pd.concat([m[m["saved_as"] != row["saved_as"]], pd.DataFrame([row])], ignore_index=True)[c.MANIFEST_COLS]
    manifest.parent.mkdir(parents=True, exist_ok=True)
    m.to_csv(manifest, index=False)
    print(f"Saved unchanged as {target}")
    print(f"SHA-256 {digest}")
    print(f"Rows {len(table)}; dates {dates.min():%Y-%m-%d} to {dates.max():%Y-%m-%d}; "
          f"prices in file: {has_price}; arrivals in file: {has_arrival}")
    if dates.isna().any():
        print(f"WARNING: {int(dates.isna().sum())} rows have a date that could not be read")
    print(f"Recorded in {manifest}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", required=True)
    ap.add_argument("--source", required=True, help='for example "CEDA", "Agmarknet portal" or "data.gov.in"')
    ap.add_argument("--kind", required=True, choices=["price", "arrival", "price_and_arrival"])
    ap.add_argument("--role", default="main", choices=["main", "fill"], help="main source for the year, or fill gaps")
    ap.add_argument("--url", default="")
    ap.add_argument("--note", default="", help="the exact steps you followed (commodity, states, dates chosen)")
    ap.add_argument("--downloaded", default=None, help="download date, YYYY-MM-DD (default: today)")
    a = ap.parse_args(argv)
    register(a.file, a.source, a.kind, a.role, a.url, a.note, a.downloaded)


if __name__ == "__main__":
    main()
