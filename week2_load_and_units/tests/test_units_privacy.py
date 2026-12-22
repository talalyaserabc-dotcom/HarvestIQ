import pandas as pd, pytest
from pipeline.units import to_kg
from pipeline.privacy import strip_personal, UNKNOWN_CODE


def rows():
    return pd.DataFrame({
        "TYPE": ["Patti", "Patti", "Sale", "Collection", "Purchase"],
        "PARTY_CODE": ["A1", "A1", "B2", "F0007", ""],
        "PARTY_NAME": ["Test Agent Co", "Test Agent Co", "Other Agent", "Ramesh Kumar", "Suresh Pal"],
        "MOBILE": ["", "", "", "1234567890", "1234567891"],
        "VILLAGE": ["", "", "", "Exampleville", "Samplepur"],
        "QTY": ["10", "1,200", "5", "3", "2"],
        "UNIT": ["Boxes", "Kg", "Crates", "Kg", " kg "],
    })


def test_units_convert_to_kg():
    out = to_kg(rows())
    assert list(out["qty_kg"]) == [240, 1200, 100, 3, 2]
    assert set(out["qty_unit"]) == {"kg"}
    assert list(out["unit_original"][:3]) == ["Boxes", "Kg", "Crates"]


def test_unknown_unit_stops_with_counts_only():
    df = rows(); df.loc[0, "UNIT"] = "Bags"
    with pytest.raises(ValueError) as e:
        to_kg(df)
    assert "1 rows with an unknown unit" in str(e.value) and "Bags" not in str(e.value)


def test_personal_data_removed():
    out, rep = strip_personal(rows())
    assert "MOBILE" not in out and "VILLAGE" not in out
    assert out.loc[3, "PARTY_NAME"] == "" and out.loc[4, "PARTY_NAME"] == ""
    assert out.loc[0, "PARTY_NAME"] == "Test Agent Co"      # agent names are kept
    assert out.loc[3, "member_code"] == "F0007" and out.loc[4, "member_code"] == UNKNOWN_CODE
    assert rep["names_removed"] == 2 and rep["mobiles_removed"] == 2 and rep["farmer_rows_without_code"] == 1
    assert "Ramesh" not in str(rep)
