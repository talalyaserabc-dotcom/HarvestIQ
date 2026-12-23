import unittest
import tempfile
import pandas as pd
from pipeline.validate import COLUMNS, build_checks, create_reports, validate_headers

def sample():
    # Entirely synthetic; no personal values copied from the source.
    return dict(zip(COLUMNS, ["EX00001","01-08-2026","Patti","AG1","Synthetic Agent",
        "", "", "Gala","M","1","Boxes","10","240","Parala","","","40/box","5%"]))

class ValidationTests(unittest.TestCase):
    def test_every_column_has_rule(self):
        checks = build_checks(pd.DataFrame([sample()]))
        self.assertEqual({c for c, *_ in checks}, set(COLUMNS))
        self.assertTrue(all(bool(mask.iloc[0]) for _, _, _, mask in checks))

    def test_invalid_value_for_each_column(self):
        bad = dict(zip(COLUMNS, ["","not-a-date","unknown","!!!","","bad","\x01",
            "unknown","unknown","-1","bad","-1","-1","bad","bad","\x01","bad","101%"]))
        for column, value in bad.items():
            with self.subTest(column=column):
                row = sample()
                row[column] = value
                checks = build_checks(pd.DataFrame([row]))
                self.assertTrue(any(not bool(mask.iloc[0]) for c, _, level, mask in checks
                                    if c == column and level == "error"))

    def test_expected_warnings(self):
        row = sample()
        row["PAY_DATE"] = "01-07-2026"
        row["AMOUNT"] = "9999"
        results = {rule: bool(mask.iloc[0]) for _, rule, _, mask in build_checks(pd.DataFrame([row]))}
        self.assertFalse(results["payment_not_before_dispatch"])
        self.assertFalse(results["candidate_rate_basis_matches_amount"])

    def test_missing_header(self):
        frame = pd.DataFrame([sample()]).drop(columns=["RATE"])
        with self.assertRaises(SystemExit):
            validate_headers(frame, "synthetic.csv")

    def test_safe_reports(self):
        data = pd.DataFrame([sample(), sample()])
        data["_source_file"] = "synthetic.csv"
        data["_source_row"] = [1, 2]
        data["_reason"] = ["exact_duplicate", "test_row"]
        with tempfile.TemporaryDirectory() as tmp:
            report = create_reports(data, build_checks(data), tmp)
            flagged = pd.read_csv(tmp + "/flagged_rows.csv")
            self.assertEqual(set(flagged.columns), {"source_file","source_row","reason"})
            self.assertEqual(len(flagged), 2)
            self.assertEqual(set(report["column"]), set(COLUMNS))
            self.assertNotIn("Synthetic Agent", flagged.to_csv(index=False))

if __name__ == "__main__":
    unittest.main()
