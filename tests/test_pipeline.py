import unittest

from src.nigeria_inflation.pipeline import build_processed_rows


class PipelineTests(unittest.TestCase):
    def test_derives_first_day_date_and_interpolates_only_designated_fields(self):
        raw = [
            {"Year":"2023","Month":"3","Inflation_Rate":"22.0","Crude Oil Price":"80","Production":"1.2","Crude Oil Export":"0.8","CPI_Food":"1","CPI_Energy":"1","CPI_Health":"1","CPI_Transport":"1","CPI_Communication":"1","CPI_Education":"1"},
            {"Year":"2023","Month":"4","Inflation_Rate":"22.5","Crude Oil Price":"","Production":"","Crude Oil Export":"","CPI_Food":"2","CPI_Energy":"2","CPI_Health":"2","CPI_Transport":"2","CPI_Communication":"2","CPI_Education":"2"},
            {"Year":"2023","Month":"5","Inflation_Rate":"23.0","Crude Oil Price":"76","Production":"1.0","Crude Oil Export":"0.6","CPI_Food":"3","CPI_Energy":"3","CPI_Health":"3","CPI_Transport":"3","CPI_Communication":"3","CPI_Education":"3"},
        ]
        rows = build_processed_rows(raw)
        self.assertEqual(rows[1]["Date"], "2023-04-01")
        self.assertEqual(rows[1]["Crude Oil Price"], "78.0")
        self.assertEqual(rows[1]["Production"], "1.1")
        self.assertEqual(rows[1]["Crude Oil Export"], "0.7")
        self.assertEqual(rows[1]["CPI_Food"], "2")
        self.assertEqual(raw[1]["Crude Oil Price"], "")

    def test_rejects_boundary_missing_value(self):
        raw = [
            {"Year":"2023","Month":"3","Inflation_Rate":"22","Crude Oil Price":"","Production":"1","Crude Oil Export":"1","CPI_Food":"1","CPI_Energy":"1","CPI_Health":"1","CPI_Transport":"1","CPI_Communication":"1","CPI_Education":"1"},
            {"Year":"2023","Month":"4","Inflation_Rate":"23","Crude Oil Price":"80","Production":"1","Crude Oil Export":"1","CPI_Food":"1","CPI_Energy":"1","CPI_Health":"1","CPI_Transport":"1","CPI_Communication":"1","CPI_Education":"1"},
        ]
        with self.assertRaisesRegex(ValueError, "boundary missing value"):
            build_processed_rows(raw)


if __name__ == "__main__":
    unittest.main()
