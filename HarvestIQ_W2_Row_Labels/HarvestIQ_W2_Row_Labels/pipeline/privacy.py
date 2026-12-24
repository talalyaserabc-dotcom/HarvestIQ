"""Remove personal data at ingest. Farmers stay only as codes (for example F0123).

Dropped for every row: MOBILE, VILLAGE.
Blanked for farmer rows (code starts with F, or TYPE is Collection/Purchase): PARTY_NAME.
Agent names are business names and are kept.
Returns the clean table and a report of counts only (safe to log).
"""
import pandas as pd

FARMER_TYPES = {"collection", "purchase"}
UNKNOWN_CODE = "F-UNK"          # farmer receipt row that has no code in the file
PERSONAL_COLUMNS = ["MOBILE", "VILLAGE"]


def is_farmer_row(df):
    code = df["PARTY_CODE"].astype(str).str.strip().str.upper()
    kind = df["TYPE"].astype(str).str.strip().str.lower()
    return code.str.startswith("F") | kind.isin(FARMER_TYPES)


def strip_personal(df):
    out = df.copy()
    farmer = is_farmer_row(out)
    report = {
        "rows": int(len(out)),
        "farmer_rows": int(farmer.sum()),
        "names_removed": int((farmer & (out["PARTY_NAME"].astype(str).str.strip() != "")).sum()),
        "mobiles_removed": int((out["MOBILE"].astype(str).str.strip() != "").sum()) if "MOBILE" in out else 0,
        "villages_removed": int((out["VILLAGE"].astype(str).str.strip() != "").sum()) if "VILLAGE" in out else 0,
    }
    out["member_code"] = ""
    code = out["PARTY_CODE"].astype(str).str.strip()
    out.loc[farmer, "member_code"] = code.where(code != "", UNKNOWN_CODE)[farmer]
    report["farmer_rows_without_code"] = int((farmer & (code == "")).sum())
    out.loc[farmer, "PARTY_NAME"] = ""
    out = out.drop(columns=[c for c in PERSONAL_COLUMNS if c in out.columns])
    return out, report
