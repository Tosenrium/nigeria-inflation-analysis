import csv
import tempfile
import unittest
from pathlib import Path
from src.nigeria_inflation.validation import validate_datasets

HEADERS = ["Year", "Month", "Inflation_Rate", "Crude Oil Price", "Production", "Crude Oil Export", "CPI_Food", "CPI_Energy", "CPI_Health", "CPI_Transport", "CPI_Communication", "CPI_Education"]

class ValidationTests(unittest.TestCase):
    def write_csv(self, path, headers, rows):
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

    def fixture(self, root):
        raw_rows, processed_rows = [], []
        for month in (1, 2, 3):
            row = {name: "1.0" for name in HEADERS}
            row.update({"Year": "2024", "Month": str(month)})
            if month == 2:
                row["Crude Oil Price"] = ""
            raw_rows.append(row)
            processed = dict(row)
            processed["Crude Oil Price"] = "2.0" if month == 2 else row["Crude Oil Price"]
            processed["Date"] = f"2024-{month:02d}-01"
            processed_rows.append(processed)
        raw_path, processed_path = root / "raw.csv", root / "processed.csv"
        self.write_csv(raw_path, HEADERS, raw_rows)
        self.write_csv(processed_path, HEADERS + ["Date"], processed_rows)
        return raw_path, processed_path

    def test_valid_files_pass_and_report_raw_missingness(self):
        with tempfile.TemporaryDirectory() as directory:
            report = validate_datasets(*self.fixture(Path(directory)))
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["raw_missing_by_column"], {"Crude Oil Price": 1})

    def test_duplicate_month_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, processed = self.fixture(Path(directory))
            with raw.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            rows.append(dict(rows[-1]))
            self.write_csv(raw, HEADERS, rows)
            report = validate_datasets(raw, processed)
            self.assertTrue(any(c["check"] == "raw_unique_months" and c["status"] == "FAIL" for c in report["checks"]))

    def test_month_gap_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, processed = self.fixture(Path(directory))
            with raw.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            rows.pop(1)
            self.write_csv(raw, HEADERS, rows)
            report = validate_datasets(raw, processed)
            self.assertTrue(any(c["check"] == "raw_monthly_continuity" and c["status"] == "FAIL" for c in report["checks"]))

    def test_processed_date_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, processed = self.fixture(Path(directory))
            with processed.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            rows[0]["Date"] = "2024-02-01"
            self.write_csv(processed, HEADERS + ["Date"], rows)
            report = validate_datasets(raw, processed)
            self.assertTrue(any(c["check"] == "processed_types_and_dates" and c["status"] == "FAIL" for c in report["checks"]))

if __name__ == "__main__":
    unittest.main()
