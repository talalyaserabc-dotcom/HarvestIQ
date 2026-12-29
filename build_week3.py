"""Build Week 3 clean tables and a daily price review with SQL. Run from the HarvestIQ project root."""
from pathlib import Path
import sys
import duckdb

ROOT = Path(__file__).resolve().parent
PRIVATE = Path.home() / "HarvestIQ-private"
SQL = ROOT / "sql"
MARKET = ROOT / "week3_market_data/data/market"
SCRIPTS = ("01_clean_transactions", "02_corrected_sales", "03_clean_sales",
           "04_payment_delay", "05_market_coverage", "06_rate_review",
           "07_daily_gross", "08_daily_reference", "09_daily_comparison")

class Stop(Exception):
    pass

def one(folder, pattern):
    paths = list(folder.glob(pattern))
    if len(paths) != 1:
        raise Stop(f"Expected one {pattern} input, found {len(paths)}.")
    return paths[0]

def register(db, name, path, aliases=None):
    if not path.is_file():
        raise Stop("Missing source: " + name)
    rel = db.read_parquet(str(path))
    cols = {c.lower() for c in rel.columns}
    projections = ["*"]
    for target, candidates in (aliases or {}).items():
        if target not in cols:
            src = next((c for c in candidates if c in cols), None)
            if not src:
                raise Stop(f"Missing column: {name}.{target}")
            projections.append(f'"{src}" AS "{target}"')
    if name in ("prices", "arrivals") and "market_key" not in cols:
        options = [c for c in cols if c.endswith("_market") and c.isidentifier()]
        if len(options) != 1:
            raise Stop("Expected a single project market column in " + name)
        projections.append(f'"{options[0]}" AS market_key')
    rel.project(", ".join(projections)).create_view(name)

def build():
    print("DuckDB:", duckdb.__version__)
    print("Definitions in project sql/ (expected once):")
    import re
    names = ("days_to_payment","rate_per_kg","gross_per_kg","gross_gap_vs_modal")
    hits = {key:[] for key in names}
    for file in sorted(SQL.rglob("*.sql")):
        src = file.read_text(encoding="utf-8-sig")
        # Mask SQL comments and string literals but keep original line numbers.
        code = re.sub(r"(?s)/\*.*?\*/|--[^\n]*|'(?:''|[^'])*'",
                      lambda m: "\n"*m[0].count("\n") + " ",src)
        for key in names:
            for match in re.finditer(r'(?i)\bas\s+"?'+key+r'\b"?',code):
                hits[key].append((file.relative_to(ROOT).as_posix(),1+code.count("\n",0,match.start())))
    for key in names:
        print(key,len(hits[key]),hits[key])
    if any(len(locations)!=1 for locations in hits.values()):
        raise Stop("Each metric must have one SQL definition.")
    statements = []
    for name in SCRIPTS:
        f = SQL / (name + ".sql")
        if not f.is_file():
            raise Stop(f"Missing sql/{f.name}. Run from the project root with the existing Step 01 file.")
        sql = f.read_text(encoding="utf-8-sig").strip()
        if not sql.startswith(("--", "/*")):
            raise Stop("Header comment required: " + f.name)
        statements.append(sql)
    dst = PRIVATE / "week3"
    dst.mkdir(parents=True, exist_ok=True)
    db = duckdb.connect(str(dst / "clean_stage.duckdb"))
    def row(q):
        return db.execute(q).fetchall()[0]
    def check(label, q):
        n = row("SELECT count(*) FROM (" + q + ") violations")[0]
        if n:
            raise Stop(f"{label}: {n}")
    def expect_unique(t, expected):
        values = row(f"SELECT count(*),count(distinct row_id) FROM {t}")
        if values != (expected, expected):
            raise Stop(f"{t}: rows/distinct IDs={values}; expected {expected} each")
        print(f"{t}: {expected} rows, unique IDs")
    try:
        clean = PRIVATE / "clean"
        keys = {"source_file":("src_file",), "source_row":("src_row",)}
        register(db, "raw_pattis", one(clean,"raw_*.parquet"), dict(keys,status=("load_status",)))
        register(db, "clean_tx", one(clean,"clean_*.parquet"), dict(keys,txn_date=("txn_dt","transaction_date","tx_date"),variety=("variety_name",)))
        register(db, "edits", one(ROOT / "HarvestIQ_W2_Row_Labels","**/data/clean/corrections.parquet"),
                 {"field":("column","column_name"), "original_value":("old_value",), "new_value":("corrected_value",)})
        register(db, "prices", MARKET/"fact_market_prices.parquet", {"variety":("variety_name",)})
        register(db, "arrivals", MARKET/"fact_market_arrivals.parquet")
        db.execute("BEGIN TRANSACTION")
        db.execute("CREATE OR REPLACE TABLE stg_transactions AS\n" + statements[0])
        expect_unique("stg_transactions",1555)
        expect_unique("clean_tx",1388)
        check("Raw vs clean ID or classification disagreement", """
          SELECT 1 FROM stg_transactions r FULL JOIN clean_tx c USING(row_id)
          WHERE r.row_id IS NULL OR lower(trim(r.status)) IS DISTINCT FROM
            CASE WHEN c.row_id IS NULL THEN 'set_aside' ELSE 'loaded' END
          OR (c.row_id IS NOT NULL AND (r.source_file IS DISTINCT FROM c.source_file
              OR r.source_row IS DISTINCT FROM c.source_row))""")
        db.execute("""CREATE TEMP VIEW checked_edits AS
            SELECT row_id,lower(trim(field)) AS field_key,original_value,new_value FROM edits""")
        check("Unknown, repeated or empty corrections", """
            SELECT row_id,field_key FROM checked_edits GROUP BY row_id,field_key
            HAVING count(*)>1 OR field_key IS NULL OR field_key NOT IN ('market','variety','grade')
            OR count(nullif(trim(new_value),''))<>1""")
        check("Orphan or stale correction", """
            SELECT 1 FROM checked_edits e LEFT JOIN clean_tx c USING(row_id)
            WHERE c.row_id IS NULL OR (
              trim(CASE e.field_key WHEN 'market' THEN c.market WHEN 'variety' THEN c.variety
                   WHEN 'grade' THEN c.grade END) IS DISTINCT FROM trim(e.original_value)
              AND trim(CASE e.field_key WHEN 'market' THEN c.market WHEN 'variety' THEN c.variety
                   WHEN 'grade' THEN c.grade END) IS DISTINCT FROM trim(e.new_value))""")
        totals = row("SELECT count(*),count(distinct row_id) FROM checked_edits")
        if totals != (1922,1202):
            raise Stop(f"Unexpected edit events / affected IDs: {totals}. Review the input version.")
        for stmt,table in zip(statements[1:5],["corrected_sales","clean_sales","sales_payments","market_coverage"]):
            db.execute(stmt)
            expect_unique(table,1388)
            check(table+" lost source IDs",f"SELECT row_id FROM clean_tx ANTI JOIN {table} USING(row_id)")
        check("Unapplied corrections","""SELECT 1 FROM checked_edits e JOIN corrected_sales c USING(row_id)
            WHERE CASE e.field_key WHEN 'market' THEN c.market WHEN 'variety' THEN c.variety
                       WHEN 'grade' THEN c.grade END IS DISTINCT FROM trim(e.new_value)""")
        print("Verified correction events / affected IDs:",*totals)
        print("Transaction date flags:",db.execute("SELECT txn_date_status,count(*) FROM clean_sales GROUP BY 1 ORDER BY 1").fetchall())
        print("Payment flags:",db.execute("SELECT pay_date_status,count(*) FROM clean_sales GROUP BY 1 ORDER BY 1").fetchall())
        print("Missing or nonpositive kg / gross / rate:",*row("""SELECT
            count(*) FILTER(WHERE qty_kg IS NULL OR qty_kg<=0),
            count(*) FILTER(WHERE gross_amount IS NULL OR gross_amount<=0),
            count(*) FILTER(WHERE rate_as_written IS NULL OR rate_as_written<=0) FROM clean_sales"""))
        print("Market candidates (all clean rows): none / one / multiple")
        for key in ("day_matches","variety_matches","grade_matches","arrival_matches"):
            print(key, *row(f"SELECT count(*) FILTER(WHERE {key}=0), count(*) FILTER(WHERE {key}=1), count(*) FILTER(WHERE {key}>1) FROM market_coverage"))
        print("Price rows with nonempty grade:",row("SELECT count(*) FROM prices WHERE nullif(trim(grade),'') IS NOT NULL")[0])
        print("Eligible payment delays:",row("SELECT count(days_to_payment) FROM sales_payments")[0])
        check("Unusable transaction dates","SELECT 1 FROM clean_sales WHERE txn_date_status<>'ok'")
        for stmt in statements[5:]:
            db.execute(stmt)
        expect_unique("rate_review",1388)
        check("Lost loaded rows", "SELECT row_id FROM clean_sales ANTI JOIN rate_review USING(row_id)")
        check("Payment/price eligibility leak", """SELECT 1 FROM rate_review
          WHERE (pay_date_status='ok') IS DISTINCT FROM (days_to_payment IS NOT NULL)
             OR (rate_status='eligible') IS DISTINCT FROM (rate_per_kg IS NOT NULL)
             OR days_to_payment<0""")
        check("Inconsistent daily coverage", """SELECT 1 FROM daily_comparison
          WHERE (match_status='candidate') IS DISTINCT FROM (gross_gap_vs_modal IS NOT NULL)
             OR (match_status='candidate') IS DISTINCT FROM (benchmark_per_kg IS NOT NULL)
             OR (match_status='candidate' AND (quote_count<>1 OR benchmark_per_kg<=0))""")
        check("Daily join changed group multiplicity", """SELECT trade_date,market_key,variety_key,size_key,
               total_qty_kg,total_gross,patti_count FROM daily_gross
               EXCEPT ALL SELECT trade_date,market_key,variety_key,size_key,total_qty_kg,total_gross,patti_count
               FROM daily_comparison""")
        if row("SELECT count(*) FROM daily_gross")!=row("SELECT count(*) FROM daily_comparison"):
            raise Stop("Daily group counts differ.")
        count,kg,amt = row("SELECT count(*),sum(qty_kg),sum(gross_amount) FROM rate_review WHERE rate_status='eligible'")
        if not count:
            raise Stop("No sales eligible for pricing; inspect the written rates.")
        n,k,a = row("SELECT sum(patti_count),sum(total_qty_kg),sum(total_gross) FROM daily_comparison")
        if n!=count or abs(k-kg)>1e-6 or a!=amt:
            raise Stop("Daily reconciliation failed for count, kg or gross.")
        print("Rate review (provisional INR/kg tolerance):",row("SELECT review_tolerance()")[0])
        print("Rate status:",db.execute("SELECT rate_status,count(*) FROM rate_review GROUP BY 1 ORDER BY 1").fetchall())
        print("Eligible rate bases:",db.execute("SELECT rate_basis,count(*) FROM rate_review WHERE rate_status='eligible' GROUP BY 1 ORDER BY 1").fetchall())
        print("Eligible / held back from prices:",count,1388-count)
        print("Daily groups:",row("SELECT count(*) FROM daily_comparison")[0])
        print("Daily review: status / groups / sales")
        for result in db.execute("SELECT match_status,count(*),sum(patti_count) FROM daily_comparison GROUP BY 1 ORDER BY 1").fetchall():
            print(*result)
        print("Candidate comparisons with identical size and quote grade:",row(
            "SELECT coalesce(sum(patti_count),0) FROM daily_comparison WHERE match_status='candidate' AND size_key=public_grade")[0])
        print("Rows with valid delay but withheld price:", row(
            "SELECT count(*) FROM rate_review WHERE days_to_payment IS NOT NULL AND rate_status<>'eligible'")[0])
        print("Public grade vocabulary: unique / overlaps with client size codes:",*row(
            """SELECT count(distinct public_grade),count(distinct public_grade) FILTER(
               WHERE public_grade IN (SELECT distinct size_key FROM daily_gross)) FROM daily_reference"""))
        print("Reconciled eligible count, kg and gross. Gaps are review candidates only.")
        db.execute("COMMIT")
        print("Week 3 review build passed. Private output: ~/HarvestIQ-private/week3/clean_stage.duckdb")
    except Exception:
        try:
            db.execute("ROLLBACK")
        except duckdb.Error:
            pass
        raise
    finally:
        db.close()

if __name__=="__main__":
    try:
        build()
    except Stop as error:
        sys.exit("STOP: "+str(error))
    except Exception as error:
        import traceback
        line = traceback.extract_tb(error.__traceback__)[-1].lineno
        print("Build stopped:",type(error).__name__,"at script line",line)
        if isinstance(error, (duckdb.BinderException, duckdb.ParserException,duckdb.CatalogException)):
            import re
            print("SQL context:", re.sub(r"'[^']*'", "'...'",str(error).splitlines()[0])[:180])
        sys.exit(1)
