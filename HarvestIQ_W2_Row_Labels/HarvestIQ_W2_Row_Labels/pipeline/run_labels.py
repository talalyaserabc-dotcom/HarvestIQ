"""One command for the row-labelling task: load -> label every row -> personal data scan.

    python -m pipeline.run_labels --zip "C:\\path\\KHAGS_apple_pattis_Dec25_Nov26.zip"

 1. pipeline.ingest      loads the 12 files, reconciles counts, removes personal data
 2. pipeline.label_rows  labels every row (loaded, loaded_with_correction, set_aside + written reason)
 3. scripts/pii_scan.py  searches outputs, logs and code for phone numbers, names, villages
"""
import argparse, subprocess, sys
from pathlib import Path

from pipeline import ingest, label_rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zip", required=True)
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="data/clean")
    ap.add_argument("--logs", default="logs")
    ap.add_argument("--no-scan", action="store_true")
    a = ap.parse_args(argv)
    print("STEP 1/3: load and reconcile\n")
    ingest.run(a.zip, a.raw, a.out, a.logs)
    print("\nSTEP 2/3: label every row\n")
    label_rows.run(a.out, a.logs)
    if a.no_scan:
        return 0
    print("\nSTEP 3/3: personal data scan\n")
    scan = Path(__file__).resolve().parent.parent / "scripts" / "pii_scan.py"
    targets = [d for d in (a.out, a.logs, "docs", "pipeline", "tests", "scripts", "sql") if Path(d).exists()]
    if subprocess.call([sys.executable, str(scan), "--raw", a.zip, "--scan", *targets]):
        sys.exit("STOP: personal data found. See the file names above.")
    print("\nRow-labelling flow finished: all checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
