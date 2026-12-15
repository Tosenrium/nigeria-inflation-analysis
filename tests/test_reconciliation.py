import csv
import tempfile
import unittest
from pathlib import Path

from src.nigeria_inflation.reconciliation import reconcile_datasets
from src.nigeria_inflation.validation import SOURCE_COLUMNS

class ReconciliationTests(unittest.TestCase):
    def write_csv(self, path, headers, rows):
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

    def fixture(self, root):
        raw, processed = [], []
        for month, value in ((1, "10"), (2, ""), (3, "14")):
            row = {name: "1.0" for name in SOURCE_COLUMNS}
            row.update({"Year": "2024", "Month": str(month), "Crude Oil Price": value})
            raw.append(row)
            out = dict(row)
            out["Crude Oil Price"] = "12.0" if month == 2 else value
            out["Date"] = f"2024-{month:02d}-01"
            processed.append(out)
        raw_path, processed_path = root / "raw.csv", root / "processed.csv"
        self.write_csv(raw_path, SOURCE_COLUMNS, raw)
        self.write_csv(processed_path, SOURCE_COLUMNS + ["Date"], processed)
        return raw_path, processed_path

    def test_observed_values_and_linear_interpolation_reconcile(self):
        with tempfile.TemporaryDirectory() as directory:
            report = reconcile_datasets(*self.fixture(Path(directory)))
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["imputed_values_reproduced"], 1)
            self.assertEqual(report["imputation_details"][0]["expected"], 12.0)

    def test_changed_observed_value_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, processed = self.fixture(Path(directory))
            with processed.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            rows[0]["CPI_Food"] = "999"
            self.write_csv(processed, SOURCE_COLUMNS + ["Date"], rows)
            report = reconcile_datasets(raw, processed)
            self.assertEqual(report["status"], "FAIL")
            self.assertTrue(any(issue["type"] == "observed_value_changed" for issue in report["issues"]))

    def test_wrong_interpolated_value_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, processed = self.fixture(Path(directory))
            with processed.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            rows[1]["Crude Oil Price"] = "13"
            self.write_csv(processed, SOURCE_COLUMNS + ["Date"], rows)
            report = reconcile_datasets(raw, processed)
            self.assertEqual(report["status"], "FAIL")
            self.assertTrue(any(issue["type"] == "interpolation_mismatch" for issue in report["issues"]))

if __name__ == "__main__":
    unittest.main()
