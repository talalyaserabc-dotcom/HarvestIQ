
from pathlib import Path
import duckdb
import csv
import hashlib
import json

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
DB_DIR = ROOT / "database"
LOG_DIR = ROOT / "logs"

DB_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

DB = DB_DIR / "khags.duckdb"
LOG = LOG_DIR / "load_log.json"

def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

con = duckdb.connect(str(DB))

con.execute("""
CREATE TABLE IF NOT EXISTS raw_transactions (
    source_file VARCHAR,
    row_number BIGINT,
    data JSON
)
""")

results = []

for file in sorted(RAW.glob("*.csv")):
    before = checksum(file)

    with file.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    original = len(rows)
    loaded = 0
    set_aside = 0

    for number, row in enumerate(rows, start=1):
        try:
            con.execute(
                "INSERT INTO raw_transactions VALUES (?, ?, ?)",
                [file.name, number, json.dumps(row)]
            )
            loaded += 1
        except Exception:
            set_aside += 1

    after = checksum(file)

    results.append({
        "file": file.name,
        "original_rows": original,
        "loaded_rows": loaded,
        "set_aside_rows": set_aside,
        "difference": original - loaded - set_aside,
        "checksum_unchanged": before == after
    })

con.close()

LOG.write_text(json.dumps(results, indent=2), encoding="utf-8")

print("Loading completed.")
print(json.dumps(results, indent=2))
