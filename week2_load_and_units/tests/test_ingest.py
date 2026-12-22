import zipfile
import pandas as pd, pytest
from pipeline import ingest

COLS = "TXN_NO,TXN_DATE,TYPE,PARTY_CODE,PARTY_NAME,MOBILE,VILLAGE,VARIETY,GRADE,QTY,UNIT,RATE,AMOUNT,MARKET,PAY_DATE,REMARKS,FREIGHT,COMMISSION"
A = "T1,01-07-2026,Patti,A1,Agent One,,,Royal,M,10,Boxes,900,9000,Azadpur,,,,"
B = "T2,02-07-2026,Sale,A1,Agent One,,,Gala,L,5,Boxes,800,4000,Parala,,,,"
T = "T3,03-07-2026,Patti,A1,TEST,,,Gala,L,1,Kg,1,1,Parala,,,,"
R = "T4,04-07-2026,Collection,F0001,Fake Farmer,1234567890,Faketown,Royal,M,3,Kg,50,150,,,,,"


C = "T5,05-08-2026,Sale,A2,Agent Two,,,Gala,L,7,Kg,70,490,Parala,,,,"


def make_zip(tmp_path, jul=(A, B, A, T, R), aug=(C,)):
    z = tmp_path / "in.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("x_2026_07.csv", "\n".join([COLS, *jul]) + "\n")
        f.writestr("x_2026_08.csv", "\n".join([COLS, *aug]) + "\n")
    return z


def run(tmp_path, z):
    return ingest.run(z, tmp_path / "raw", tmp_path / "clean", tmp_path / "logs")


def test_counts_reconcile_and_reasons(tmp_path):
    log = run(tmp_path, make_zip(tmp_path)).set_index("month")
    jul = log.loc["2026-07"]
    assert (jul.rows_in_file, jul.rows_in_raw_table, jul.loaded, jul.set_aside, jul.difference) == (5, 5, 2, 3, 0)
    assert (jul.exact_duplicate, jul.test_row, jul.member_receipt) == (1, 1, 1)
    assert log.loc["2026-08"].loaded == 1 and log.checksum_match.all()


def test_no_personal_data_in_outputs(tmp_path):
    run(tmp_path, make_zip(tmp_path))
    import duckdb
    df = duckdb.sql(f"SELECT * FROM read_parquet('{(tmp_path / 'clean' / 'raw_pattis.parquet').as_posix()}')").df()
    assert "MOBILE" not in df and "VILLAGE" not in df
    text = df.astype(str).to_csv() + (tmp_path / "logs" / "load_log.md").read_text()
    assert "Fake Farmer" not in text and "1234567890" not in text and "Faketown" not in text


def test_second_run_gives_same_result(tmp_path):
    z = make_zip(tmp_path)
    first = run(tmp_path, z); second = run(tmp_path, z)
    assert first.drop(columns=[]).equals(second)


def test_changed_raw_file_stops_the_run(tmp_path):
    z = make_zip(tmp_path); run(tmp_path, z)
    (tmp_path / "raw" / "x_2026_07.csv").write_text("tampered")
    with pytest.raises(SystemExit):
        run(tmp_path, z)


def test_make_clean_one_unit_and_codes(tmp_path):
    from pipeline import make_clean
    run(tmp_path, make_zip(tmp_path))
    make_clean.run(tmp_path / "clean", tmp_path / "logs")
    import duckdb
    df = duckdb.sql(f"SELECT * FROM read_parquet('{(tmp_path / 'clean' / 'clean_pattis.parquet').as_posix()}')").df()
    assert set(df["qty_unit"]) == {"kg"} and len(df) == 3          # 2 July + 1 August loaded rows
    assert df["qty_kg"].sum() == 240 + 120 + 7
    assert not {"QTY", "UNIT", "qty_original", "unit_original"} & set(df.columns)   # only kg in the clean table
    assert "unit_log" in str(list((tmp_path / "logs").glob("unit_log.md"))[0])


def test_run_all_flow(tmp_path, monkeypatch):
    from pipeline import run_all
    z = make_zip(tmp_path)
    run_all.main(["--zip", str(z), "--raw", str(tmp_path / "raw"), "--out", str(tmp_path / "clean"),
                  "--logs", str(tmp_path / "logs"), "--no-scan"])
    assert (tmp_path / "clean" / "clean_pattis.parquet").exists() and (tmp_path / "logs" / "unit_log.md").exists()


def test_unresolved_rows_and_members(tmp_path):
    from pipeline import make_clean
    no_code = "T6,06-07-2026,Purchase,,Nameless Farmer,,,Gala,L,2,Kg,50,100,,,,,"
    z = make_zip(tmp_path, jul=(A, B, R, R, no_code))                     # R repeated: an exact duplicate of a receipt
    run(tmp_path, z); make_clean.run(tmp_path / "clean", tmp_path / "logs")
    import duckdb
    codes = duckdb.sql(f"SELECT member_code FROM read_parquet('{(tmp_path / 'clean' / 'dim_member.parquet').as_posix()}')").df()
    assert list(codes["member_code"]) == ["F0001"]                       # F-UNK is not a member
    log = (tmp_path / "logs" / "unit_log.md").read_text()
    assert "1 receipt rows have no member code" in log and "not a member identity" in log
    assert "1 exact_duplicate" in log and "Nameless" not in log
