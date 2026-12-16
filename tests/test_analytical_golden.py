import hashlib
import json
import unittest
from pathlib import Path

from src.nigeria_inflation.analytics import build_analytical_report

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = ROOT / "tests" / "fixtures" / "analytical_golden.json"
SOURCE_PATH = ROOT / "data" / "NigeriaInflationRates.csv"


class AnalyticalGoldenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
        raw_bytes = SOURCE_PATH.read_bytes()
        blob_header = f"blob {len(raw_bytes)}\\0".encode("ascii")
        cls.git_blob_sha = hashlib.sha1(blob_header + raw_bytes).hexdigest()
        cls.report = build_analytical_report(SOURCE_PATH)

    def test_source_fingerprint_and_coverage_match_golden(self):
        self.assertEqual(self.git_blob_sha, self.golden["source_git_blob_sha"])
        self.assertEqual(self.report["record_count"], self.golden["record_count"])
        self.assertEqual(self.report["coverage"], self.golden["coverage"])

    def test_headline_inflation_descriptive_metrics_match_golden(self):
        actual = self.report["metrics"]["inflation_rate"]
        expected = self.golden["metrics"]["inflation_rate"]
        self.assertEqual(actual["count"], expected["count"])
        for key in ("mean", "minimum", "maximum", "sample_std_dev"):
            self.assertAlmostEqual(actual[key], expected[key], places=10)

    def test_headline_inflation_cpi_correlations_match_golden(self):
        actual = self.report["metrics"]
        for key in (
            "correlation_with_cpi_food",
            "correlation_with_cpi_transport",
            "correlation_with_cpi_health",
        ):
            self.assertAlmostEqual(actual[key], self.golden["metrics"][key], places=10)


if __name__ == "__main__":
    unittest.main()
