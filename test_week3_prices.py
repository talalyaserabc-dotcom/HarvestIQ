"""Run SQL pricing checks with fictional input only. No project Parquet or private DB is read."""
from pathlib import Path
import duckdb

def main():
    root = Path(__file__).resolve().parent / "sql"
    with duckdb.connect(":memory:") as con:
        con.execute("""CREATE TABLE sales_payments AS
        SELECT id AS row_id, '2026-01-03'::DATE AS txn_date, m AS market, v AS variety,
               'M' AS grade, q AS qty_kg, a AS gross_amount, r AS rate_as_written, 4 AS days_to_payment
        FROM (VALUES (1,'A','V',  1,  40,  40),
                     (2,'A','V',  3, 180,1440),
                     (3,'A','V',  2,  10,  50),
                     (4,'A','U',  2,  60,3000),
                     (5,'CA store','V',2,80,40),
                     (6,'B','V',  4, 160,  40),
                     (7,'C','V',  4, 160,  40),
                     (8,'D','V',  1,  20,  20)) t(id,m,v,q,a,r)""")
        con.execute("""CREATE TABLE prices AS
            SELECT DATE '2026-01-03' AS "date", m AS market_key, 'V' AS variety, g AS grade, p AS modal_per_kg
            FROM (VALUES ('A','FAQ',50),('B','FAQ',39),('B','Other',42),
                         ('C','FAQ',0),('CA store','FAQ',27),('D','FAQ',25)) t(m,g,p)""")
        files = [next(root.glob(str(i).zfill(2)+"_*.sql")) for i in range(6,10)]
        for repeat in range(2):
            for file in files:
                con.execute(file.read_text(encoding="utf-8-sig"))
            records = con.execute("""SELECT market_key,variety_key,match_status,gross_gap_vs_modal,
                                  patti_count FROM daily_comparison ORDER BY 1,2""").fetchall()
            assert len(records)==6 and sum(t[-1] for t in records)==7
            assert ('a','v','candidate',5.0,2) in records  # (40+180)/(1+3) minus 50
            assert ('d','v','candidate',-5.0,1) in records
            assert {t[2] for t in records if t[3] is None}=={'ambiguous','no_quote','invalid_quote','storage_pending'}
            assert con.execute("SELECT rate_basis FROM rate_review WHERE row_id<=4 ORDER BY row_id").fetchall()==[
                ('kg',),('box',),(None,),('quintal',)]
            assert con.execute("SELECT days_to_payment FROM rate_review WHERE rate_status='unplaced'").fetchall()==[(4,)]
    print("Pricing tests passed twice: weights, bases, exclusion, missing/invalid/duplicate quotes, storage and signed gaps.")
if __name__=="__main__":
    main()
