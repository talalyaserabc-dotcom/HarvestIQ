import argparse
import csv
import re
from pathlib import Path

PATTERNS = {
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "phone": re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"),
    "aadhaar_like": re.compile(r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"),
    "pan_like": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
}

def scan_file(path):
    findings = {name: 0 for name in PATTERNS}

    try:
        with path.open("r", encoding="utf-8-sig", newline="", errors="replace") as file:
            reader = csv.reader(file)
            for row in reader:
                for cell in row:
                    for name, pattern in PATTERNS.items():
                        findings[name] += len(pattern.findall(cell))
    except Exception:
        return None

    return findings

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", required=True)
    parser.add_argument("--scan", nargs="*", default=[])
    args = parser.parse_args()

    total = {name: 0 for name in PATTERNS}
    scanned = 0

    raw_folder = Path(args.raw)
    scan_paths = [raw_folder] + [Path(p) for p in args.scan]

    for location in scan_paths:
        if not location.exists():
            print(f"Not found: {location}")
            continue

        files = [location] if location.is_file() else location.rglob("*")

        for path in files:
            if path.is_file() and path.suffix.lower() in {".csv", ".txt"}:
                result = scan_file(path)
                if result is None:
                    continue

                scanned += 1
                for name, count in result.items():
                    total[name] += count

    print(f"Files scanned: {scanned}")
    print("Potential matches (counts only; values are not displayed):")
    for name, count in total.items():
        print(f"{name}: {count}")

if __name__ == "__main__":
    main()