"""One command for the week 2 flow: load -> units and codes -> personal data scan.

    python -m pipeline.run_all --zip "C:\\path\\KHAGS_apple_pattis_Dec25_Nov26.zip"

Steps (each one stops the run if its checks fail):
 1. pipeline.ingest      loads the 12 files, reconciles counts, removes personal data
 2. pipeline.make_clean  converts quantities to kg, builds the members table (codes only)
 3. scripts/pii_scan.py  searches outputs, logs and code for phone numbers, names, villages
"""
import argparse, subprocess, sys
from pathlib import Path

from pipeline import ingest, make_clean


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zip", required=True)
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="data/clean")
    ap.add_argument("--logs", default="logs")
    ap.add_argument("--no-scan", action="store_true", help="skip the personal data scan")
    a = ap.parse_args(argv)

    print("STEP 1/3: load and reconcile\n")
    ingest.run(a.zip, a.raw, a.out, a.logs)
    print("\nSTEP 2/3: one unit (kg) and farmer codes\n")
    make_clean.run(a.out, a.logs)
    if a.no_scan:
        return 0
    print("\nSTEP 3/3: personal data scan\n")
    scan = Path(__file__).resolve().parent.parent / "scripts" / "pii_scan.py"
    targets = [d for d in (a.out, a.logs, "docs", "pipeline", "tests", "scripts") if Path(d).exists()]
    code = subprocess.call([sys.executable, str(scan), "--raw", a.zip, "--scan", *targets])
    if code:
        sys.exit("STOP: personal data found. See the file names above.")
    print("\nWeek 2 flow finished: all checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
