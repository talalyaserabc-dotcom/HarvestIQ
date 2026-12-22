"""Search outputs, logs and repository files for personal data. Prints counts only.

Usage: python scripts/pii_scan.py --raw path/to/KHAGS_...zip --scan data/clean logs docs .
The farmer names, mobile numbers and villages to look for are read from the raw file
in memory and are never printed or written. Exit code 1 if anything is found.
"""
import argparse, io, re, sys, zipfile
from pathlib import Path
import pandas as pd

SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules", "raw"}
TEXT_EXT = {".csv", ".txt", ".md", ".log", ".json", ".py", ".sql", ".yml", ".yaml", ".html", ".toml"}
PHONE = re.compile(r"(?<!\d)[6-9]\d{9}(?!\d)")
# The client's own name contains a village name; this exact phrase is not an address.
ALLOWED_PHRASES = ["kotgarh hills apple growers society"]


def load_sensitive(raw):
    frames = []
    if raw.lower().endswith(".zip"):
        with zipfile.ZipFile(raw) as z:
            for n in z.namelist():
                if n.lower().endswith(".csv"):
                    frames.append(pd.read_csv(z.open(n), dtype=str, encoding="utf-8-sig").fillna(""))
    else:
        frames.append(pd.read_csv(raw, dtype=str, encoding="utf-8-sig").fillna(""))
    d = pd.concat(frames, ignore_index=True)
    farmer = d["PARTY_CODE"].str.upper().str.startswith("F") | d["TYPE"].str.lower().isin(["collection", "purchase"])
    names = {n.strip().lower() for n in d.loc[farmer, "PARTY_NAME"] if len(n.strip()) >= 4}
    villages = {v.strip().lower() for v in d["VILLAGE"] if len(v.strip()) >= 4}
    phones = {re.sub(r"\D", "", m) for m in d["MOBILE"] if m.strip()}
    return names, villages, phones


def text_of(path):
    if path.suffix.lower() in TEXT_EXT:
        return path.read_text(encoding="utf-8", errors="ignore")
    if path.suffix.lower() == ".parquet":
        import duckdb
        return duckdb.sql(f"SELECT * FROM read_parquet('{path.as_posix()}')").df().astype(str).to_csv(index=False)
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--scan", nargs="+", required=True)
    a = ap.parse_args()
    names, villages, phones = load_sensitive(a.raw)
    name_re = re.compile(r"\b(" + "|".join(map(re.escape, sorted(names))) + r")\b") if names else None
    vill_re = re.compile(r"\b(" + "|".join(map(re.escape, sorted(villages))) + r")\b") if villages else None
    found, files = 0, 0
    for root in a.scan:
        for p in Path(root).rglob("*"):
            if p.is_dir() or any(part in SKIP_DIRS for part in p.parts) or p.suffix.lower() == ".zip":
                continue
            t = text_of(p)
            if not t:
                continue
            files += 1
            low = t.lower()
            for phrase in ALLOWED_PHRASES:
                low = low.replace(phrase, " ")
            hits = {
                "phone": sum(1 for m in PHONE.findall(t)),
                "farmer name": len(name_re.findall(low)) if name_re else 0,
                "village": len(vill_re.findall(low)) if vill_re else 0,
            }
            if any(hits.values()):
                found += sum(hits.values())
                print(f"FOUND in {p}: " + ", ".join(f"{k} x{v}" for k, v in hits.items() if v))
    print(f"Scanned {files} files: {'FAILED, ' + str(found) + ' matches' if found else 'no personal data found'}.")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
