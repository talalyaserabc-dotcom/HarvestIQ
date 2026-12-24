from pathlib import Path
import csv

def test_raw_folder_contains_12_files():
    raw_folder = Path("raw")
    files = list(raw_folder.glob("*.csv"))
    assert len(files) == 12

def test_all_raw_files_are_not_empty():
    raw_folder = Path("raw")
    files = list(raw_folder.glob("*.csv"))
    assert files

    for file in files:
        assert file.stat().st_size > 0

def test_csv_files_have_headers():
    raw_folder = Path("raw")
    files = list(raw_folder.glob("*.csv"))

    for file in files:
        with file.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            assert header is not None
            assert len(header) > 0