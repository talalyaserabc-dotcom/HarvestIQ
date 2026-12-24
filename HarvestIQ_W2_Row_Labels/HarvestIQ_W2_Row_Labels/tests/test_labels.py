import duckdb
from pipeline import ingest, label_rows
from tests.test_ingest import COLS, make_zip

PLAIN = "T1,01-07-2026,Patti,A1,Agent One,,,Royal Delicious,M,10,Boxes,900,9000,Azadpur,,,,"
FIXABLE = "T2,02-07-2026,Patti,A1,Agent One,,,RD,Large,5,Boxes,800,4000,Delhi Azadpur,,,,"
TEST = "T3,03-07-2026,Patti,A1,TEST,,,Gala,L,1,Kg,1,1,Parala,,,,"
RECEIPT = "T4,04-07-2026,Collection,F0001,Fake Farmer,,,Royal,M,3,Kg,50,150,,,,,"
BAD_DATE = "T7,31-31-2026,Patti,A1,Agent One,,,Gala,L,1,Kg,50,50,Parala,,,,"


def build(tmp_path):
    z = make_zip(tmp_path, jul=(PLAIN, FIXABLE, PLAIN, TEST, RECEIPT, BAD_DATE), aug=(PLAIN.replace("T1", "T9"),))
    ingest.run(z, tmp_path / "raw", tmp_path / "clean", tmp_path / "logs")
    label_rows.run(tmp_path / "clean", tmp_path / "logs")
    q = lambda f, sql: duckdb.sql(sql.replace("X", f"read_parquet('{(tmp_path / 'clean' / f).as_posix()}')")).fetchall()
    return q


def test_every_row_has_one_label_and_labels_add_up(tmp_path):
    q = build(tmp_path)
    assert dict(q("raw_pattis.parquet", "select status, count(*) from X group by 1")) == {
        "loaded": 2, "loaded_with_correction": 1, "set_aside": 4}          # 7 rows, nothing blank
    assert q("raw_pattis.parquet", "select count(*) from X where status = '' or status is null")[0][0] == 0
    assert q("raw_pattis.parquet", "select count(*) - count(distinct row_id) from X")[0][0] == 0


def test_set_aside_rows_have_written_reasons(tmp_path):
    q = build(tmp_path)
    rows = q("set_aside.parquet", "select reason_code, reason_text, duplicate_of from X order by reason_code")
    assert [r[0] for r in rows] == ["exact_duplicate", "member_receipt", "test_row", "unreadable_date"]
    assert all(len(r[1].strip()) > 10 for r in rows)
    assert rows[0][2].endswith(":1")                       # the duplicate points to the row that was kept


def test_corrections_are_recorded_for_corrected_rows_only(tmp_path):
    q = build(tmp_path)
    rows = q("corrections.parquet", "select field, original_value, new_value, rule_id from X order by field")
    assert rows == [("GRADE", "Large", "L", "SIZE-MAP"), ("MARKET", "Delhi Azadpur", "Azadpur", "D8"),
                    ("VARIETY", "RD", "Royal Delicious", "A6")]
    assert q("raw_pattis.parquet", "select count(*) from X where status='loaded_with_correction'")[0][0] == 1
