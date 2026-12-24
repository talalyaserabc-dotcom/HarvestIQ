"""Build a clean submission zip: code, docs and screenshots only.

Leaves out the client's raw files, all data outputs, the virtual environment and caches,
and refuses to finish if a data file or the .venv folder slips in.

    python scripts/make_submission.py            -> week2_submission.zip in the parent folder
"""
import sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INCLUDE_DIRS = ["pipeline", "scripts", "tests", "docs", "Screenshots", "screenshots"]
INCLUDE_FILES = ["README.md", "Makefile", ".gitignore", "requirements.txt"]
BLOCKED_PARTS = {".venv", "venv", "data", "logs", ".pytest_cache", "__pycache__", ".git"}
BLOCKED_SUFFIXES = {".csv", ".parquet", ".duckdb", ".zip", ".pyc"}


def allowed(p: Path) -> bool:
    return not (BLOCKED_PARTS & set(p.relative_to(ROOT).parts)) and p.suffix.lower() not in BLOCKED_SUFFIXES


def main():
    out = ROOT.parent / "week2_submission.zip"
    files = [ROOT / f for f in INCLUDE_FILES if (ROOT / f).exists()]
    for d in INCLUDE_DIRS:
        if (ROOT / d).exists():
            files += [p for p in (ROOT / d).rglob("*") if p.is_file()]
    files = sorted({p for p in files if allowed(p)})
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, Path(ROOT.name) / p.relative_to(ROOT))
    with zipfile.ZipFile(out) as z:
        bad = [n for n in z.namelist() if BLOCKED_PARTS & set(Path(n).parts[1:]) or Path(n).suffix.lower() in BLOCKED_SUFFIXES]
    if bad:
        out.unlink()
        sys.exit(f"STOP: {len(bad)} blocked files were about to be included; zip removed.")
    print(f"Created {out} with {len(files)} files, {out.stat().st_size / 1024:.0f} KB. No data, .venv or cache included.")


if __name__ == "__main__":
    main()
