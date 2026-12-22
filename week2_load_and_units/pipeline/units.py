"""Quantity conversion: every quantity ends up in one unit, kilograms.

Rule (BRD business rule 1, requirement R5): 1 box = 24 kg, 1 crate = 20 kg, 1 kg = 1 kg.
No row in the twelve files states a different weight, so the rule applies to every row.
"""
import pandas as pd

STANDARD_UNIT = "kg"
KG_PER_UNIT = {"kg": 1.0, "box": 24.0, "boxes": 24.0, "crate": 20.0, "crates": 20.0}


def to_kg(df, qty_col="QTY", unit_col="UNIT"):
    """Return a copy with qty_original, unit_original, qty_kg and qty_unit ('kg').

    A quantity that is not a number or a unit that is not in the rule stops the run.
    The message gives counts only, never row contents.
    """
    out = df.copy()
    qty = pd.to_numeric(out[qty_col].astype(str).str.replace(",", ""), errors="coerce")
    unit = out[unit_col].astype(str).str.strip().str.lower()
    bad_qty = int(qty.isna().sum())
    bad_unit = int((~unit.isin(KG_PER_UNIT)).sum())
    if bad_qty or bad_unit:
        raise ValueError(
            f"Unit check failed: {bad_qty} rows with a non-numeric quantity, "
            f"{bad_unit} rows with an unknown unit (allowed: {sorted(KG_PER_UNIT)})."
        )
    out["qty_original"] = out[qty_col]
    out["unit_original"] = out[unit_col]
    out["qty_kg"] = qty * unit.map(KG_PER_UNIT)
    out["qty_unit"] = STANDARD_UNIT
    return out
