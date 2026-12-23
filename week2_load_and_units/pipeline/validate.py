"""Week 2 validation on the original strings, before personal data is removed."""
from pathlib import Path
from datetime import datetime
import pandas as pd
import math

COLUMNS = ("TXN_NO", "TXN_DATE", "TYPE", "PARTY_CODE", "PARTY_NAME",
           "MOBILE", "VILLAGE", "VARIETY", "GRADE", "QTY", "UNIT", "RATE",
           "AMOUNT", "MARKET", "PAY_DATE", "REMARKS", "FREIGHT", "COMMISSION")
TYPES = {"patti", "sale", "agent patti", "collection", "purchase"}
RECEIPTS = {"collection", "purchase"}
VARIETIES = {"royal", "rd", "delicious", "royal delicious", "red gold", "rg",
             "gala", "galla", "royal gala", "granny", "gs", "granny smith", "golden"}
GRADES = {"el", "xl", "extra large", "l", "large", "m", "medium", "s", "small",
          "es", "extra small", "pittu", "pitto"}
MARKETS = {"azadpur", "delhi azadpur", "parala", "bhattakufar",
           "shimla (bhattakufar)", "chandigarh", "ca store"}
UNITS = {"kg": 1, "boxes": 24, "crates": 20}
DATE_FORMATS = ("%d-%m-%Y", "%d/%m/%y", "%d/%m/%Y", "%d-%b-%Y", "%d-%b-%y", "%Y-%m-%d")
# Provisional diagnostic tolerance, not a final accounting decision.
AMOUNT_REL_TOL = 0.005

def validate_headers(df, source):
    missing = set(COLUMNS) - set(df.columns)
    extra = set(df.columns) - set(COLUMNS)
    if missing or extra or len(df.columns) != len(COLUMNS):
        raise SystemExit(f"STOP: invalid column structure in {Path(source).name}; "
                         f"missing expected columns={len(missing)}, unexpected={len(extra)}.")

def parse_date(value):
    for fmt in DATE_FORMATS:
        try:
            return pd.Timestamp(datetime.strptime(value, fmt))
        except (ValueError, TypeError, OverflowError):
            pass
    return pd.NaT

def build_checks(df, amount_rel_tol=AMOUNT_REL_TOL):
    """Return (column, rule, severity, pass mask). Never emit raw data values."""
    s = {c: df[c].astype("string").fillna("").str.strip() for c in COLUMNS}
    lower = {c: v.str.lower() for c, v in s.items()}
    txn = s["TXN_DATE"].map(parse_date)
    pay = s["PAY_DATE"].map(parse_date)
    receipt = lower["TYPE"].isin(RECEIPTS)
    number = {c: pd.to_numeric(s[c], errors="coerce") for c in ("QTY", "RATE", "AMOUNT")}
    positive = {c: n.notna() & n.map(lambda x: math.isfinite(x) if pd.notna(x) else False) & n.gt(0)
                for c, n in number.items()}
    checks = []
    def add(column, rule, severity, mask):
        checks.append((column, rule, severity, mask.fillna(False).astype(bool)))

    add("TXN_NO", "transaction_id_present", "error", s["TXN_NO"].ne(""))
    add("TXN_DATE", "date_in_release_period", "error",
        txn.notna() & txn.between(pd.Timestamp("2025-12-01"), pd.Timestamp("2026-11-30")))
    add("TYPE", "known_transaction_type", "error", lower["TYPE"].isin(TYPES))
    add("PARTY_CODE", "optional_alphanumeric_code", "error",
        s["PARTY_CODE"].eq("") | s["PARTY_CODE"].str.fullmatch(r"[A-Za-z0-9_-]+"))
    add("PARTY_CODE", "member_code_present_on_receipt", "warning", ~receipt | s["PARTY_CODE"].ne(""))
    add("PARTY_NAME", "party_name_present", "error", s["PARTY_NAME"].ne(""))
    add("MOBILE", "optional_ten_digit_phone", "error",
        s["MOBILE"].eq("") | s["MOBILE"].str.fullmatch(r"[0-9]{10}"))
    for c in ("VILLAGE", "REMARKS"):
        add(c, "optional_text_without_control_characters", "error",
            ~s[c].str.contains(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", regex=True))
    add("VARIETY", "known_variety_alias", "error", lower["VARIETY"].isin(VARIETIES))
    add("GRADE", "known_grade_alias", "error", lower["GRADE"].isin(GRADES))
    for c in ("QTY", "RATE", "AMOUNT"):
        add(c, "finite_positive_number", "error", positive[c])
    add("UNIT", "known_quantity_unit", "error", lower["UNIT"].isin(UNITS))
    add("MARKET", "market_valid_for_transaction_type", "error",
        (~receipt & lower["MARKET"].isin(MARKETS)) |
        (receipt & lower["MARKET"].isin({"", "society shed"})))
    add("PAY_DATE", "optional_parseable_payment_date", "error", s["PAY_DATE"].eq("") | pay.notna())
    add("PAY_DATE", "payment_not_before_dispatch", "warning",
        s["PAY_DATE"].eq("") | (pay.notna() & txn.notna() & pay.ge(txn)))
    add("FREIGHT", "optional_nonnegative_freight_format", "error", s["FREIGHT"].eq("") |
        lower["FREIGHT"].str.fullmatch(r"[0-9]+(?:\.[0-9]+)?\s*(?:/\s*(?:box|kg))?"))
    commission = pd.to_numeric(s["COMMISSION"].str.rstrip("%").str.strip(), errors="coerce")
    add("COMMISSION", "optional_percent_between_0_and_100", "error", s["COMMISSION"].eq("") |
        (s["COMMISSION"].str.fullmatch(r"[0-9]+(?:\.[0-9]+)?\s*%?") & commission.between(0,100)))
    qty_kg = number["QTY"] * lower["UNIT"].map(UNITS)
    errors = pd.concat([(number["AMOUNT"] - qty_kg * number["RATE"] / basis).abs()
                        for basis in (1,24,100)], axis=1)
    # D1/D2: check amount against possible rate bases. Flag only, do not change
    # row classification or exclude it from every metric. Price-measure logic owns that.
    add("AMOUNT", "candidate_rate_basis_matches_amount", "warning",
        errors.min(axis=1).le(number["AMOUNT"] * amount_rel_tol))
    return checks

def create_reports(df, checks, log_dir):
    """Persist safe identifiers, rule names and counts only, never raw values."""
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    loc = df[["_source_file", "_source_row"]].rename(
        columns={"_source_file": "source_file", "_source_row": "source_row"})
    flagged = loc.loc[df["_reason"].isin(["exact_duplicate", "test_row"])].copy()
    flagged["reason"] = df.loc[flagged.index, "_reason"]
    flagged.to_csv(log_dir / "flagged_rows.csv", index=False)
    summaries, issues = [], []
    for column, rule, severity, passed in checks:
        for source, indices in df.groupby("_source_file", sort=True).groups.items():
            n = len(indices)
            failed = int((~passed.loc[indices]).sum())
            summaries.append({"source_file": source, "column": column, "rule": rule,
                              "severity": severity, "checked": n, "passed": n-failed,
                              "failed": failed, "result": "PASS" if not failed else
                              ("WARNING" if severity == "warning" else "FAIL")})
        bad = loc.loc[~passed].copy()
        bad["column"], bad["rule"], bad["severity"] = column, rule, severity
        issues.append(bad)
    report = pd.DataFrame(summaries)
    report.to_csv(log_dir / "validation_summary.csv", index=False)
    pd.concat(issues, ignore_index=True).to_csv(log_dir / "validation_issues.csv", index=False)
    print("\nCOLUMN VALIDATION (all monthly files)")
    for column in COLUMNS:
        subset = report[report["column"] == column]
        error = int(subset.loc[subset["severity"] == "error", "failed"].sum())
        warning = int(subset.loc[subset["severity"] == "warning", "failed"].sum())
        print(f"{column}: {'FAIL' if error else 'WARNING' if warning else 'PASS'} "
              f"| error rule failures={error} | warning rule failures={warning}")
    for reason in ("exact_duplicate", "test_row"):
        print(f"{reason}: {int(flagged['reason'].eq(reason).sum())}")
    return report

def validate_rows(df, log_dir):
    """Called on every load before strip_personal. Fail on fatal validations."""
    import pandera.pandas as pa
    from pandera.errors import SchemaError, SchemaErrors
    checks = build_checks(df)
    report = create_reports(df, checks, log_dir)
    # Pandera validates the boolean rule outcomes, not private input values.
    # Even an exception cannot print names, phone numbers or raw failure cases.
    masks = {f"{column}__{rule}": passed for column, rule, severity, passed in checks
             if severity == "error"}
    schema = pa.DataFrameSchema({key: pa.Column(bool, pa.Check.eq(True))
                                 for key in masks}, strict=True)
    try:
        schema.validate(pd.DataFrame(masks), lazy=True)
    except (SchemaError, SchemaErrors):
        raise SystemExit("STOP: column validation failed. See validation_summary.csv "
                         "and validation_issues.csv for safe row references.") from None
    print("All mandatory column validation checks passed.")
    return report
