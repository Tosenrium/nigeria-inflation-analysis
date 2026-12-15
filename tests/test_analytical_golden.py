import csv
import hashlib
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = ROOT / "tests" / "fixtures" / "analytical_golden.json"
SOURCE_PATH = ROOT / "data" / "NigeriaInflationRates.csv"


def pearson(left, right):
    left_mean = sum(left) / len(left)
    right_mean = sum(right) / len(right)
    numerator = sum((x - left_mean) * (y - right_mean) for x, y in zip(left, right))
    left_ss = sum((x - left_mean) ** 2 for x in left)
    right_ss = sum((y - right_mean) ** 2 for y in right)
    return numerator / math.sqrt(left_ss * right_ss)


class AnalyticalGoldenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
        raw_bytes = SOURCE_PATH.read_bytes()
        blob_header = f"blob {len(raw_bytes)}\\0".encode("ascii")
        cls.git_blob_sha = hashlib.sha1(blob_header + raw_bytes).hexdigest()
        with SOURCE_PATH.open(encoding="utf-8-sig", newline="") as handle:
            cls.rows = list(csv.DictReader(handle))

    def test_source_fingerprint_and_coverage_match_golden(self):
        self.assertEqual(self.git_blob_sha, self.golden["source_git_blob_sha"])
        self.assertEqual(len(self.rows), self.golden["record_count"])
        first, last = self.rows[0], self.rows[-1]
        self.assertEqual(f'{int(first["Year"]):04d}-{int(first["Month"]):02d}', self.golden["coverage"]["start"])
        self.assertEqual(f'{int(last["Year"]):04d}-{int(last["Month"]):02d}', self.golden["coverage"]["end"])

    def test_headline_inflation_descriptive_metrics_match_golden(self):
        values = [float(row["Inflation_Rate"]) for row in self.rows]
        expected = self.golden["metrics"]["inflation_rate"]
        mean = sum(values) / len(values)
        sample_std = math.sqrt(sum((x - mean) ** 2 for x in values) / (len(values) - 1))
        self.assertEqual(len(values), expected["count"])
        self.assertAlmostEqual(mean, expected["mean"], places=10)
        self.assertAlmostEqual(min(values), expected["minimum"], places=10)
        self.assertAlmostEqual(max(values), expected["maximum"], places=10)
        self.assertAlmostEqual(sample_std, expected["sample_std_dev"], places=10)

    def test_headline_inflation_cpi_correlations_match_golden(self):
        inflation = [float(row["Inflation_Rate"]) for row in self.rows]
        for column, key in (
            ("CPI_Food", "correlation_with_cpi_food"),
            ("CPI_Transport", "correlation_with_cpi_transport"),
            ("CPI_Health", "correlation_with_cpi_health"),
        ):
            cpi = [float(row[column]) for row in self.rows]
            self.assertAlmostEqual(pearson(inflation, cpi), self.golden["metrics"][key], places=10)


if __name__ == "__main__":
    unittest.main()
