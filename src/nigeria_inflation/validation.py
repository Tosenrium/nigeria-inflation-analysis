"""Validate source and processed monthly inflation CSV files using stdlib."""
from __future__ import annotations
import argparse
import csv
import json
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

SOURCE_COLUMNS = ["Year", "Month", "Inflation_Rate", "Crude Oil Price", "Production", "Crude Oil Export", "CPI_Food", "CPI_Energy", "CPI_Health", "CPI_Transport", "CPI_Communication", "CPI_Education"]
NUMERIC_COLUMNS = SOURCE_COLUMNS[2:]
PROCESSED_COLUMNS = SOURCE_COLUMNS + ["Date"]

def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: CSV has no header")
        return list(reader.fieldnames), list(reader)

def _month_index(year: int, month: int) -> int:
    return year * 12 + month - 1

def validate_datasets(raw_path: Path, processed_path: Path) -> dict[str, Any]:
    raw_columns, raw_rows = _read_csv(raw_path)
    processed_columns, processed_rows = _read_csv(processed_path)
    checks: list[dict[str, Any]] = []
    def record(name: str, passed: bool, detail: str) -> None:
        checks.append({"check": name, "status": "PASS" if passed else "FAIL", "detail": detail})

    record("raw_schema", raw_columns == SOURCE_COLUMNS, f"Expected {SOURCE_COLUMNS}; found {raw_columns}")
    record("processed_schema", processed_columns == PROCESSED_COLUMNS, f"Expected {PROCESSED_COLUMNS}; found {processed_columns}")
    parse_errors: list[str] = []
    keys: list[tuple[int, int]] = []
    raw_missing: Counter[str] = Counter()
    for line, row in enumerate(raw_rows, start=2):
        try:
            year, month = int(row["Year"]), int(row["Month"])
            date(year, month, 1)
            keys.append((year, month))
        except (KeyError, TypeError, ValueError):
            parse_errors.append(f"raw line {line}: invalid Year/Month")
            continue
        for column in NUMERIC_COLUMNS:
            value = (row.get(column) or "").strip()
            if not value:
                raw_missing[column] += 1
            else:
                try:
                    float(value)
                except ValueError:
                    parse_errors.append(f"raw line {line}: {column} is not numeric: {value!r}")
    record("raw_types", not parse_errors, "; ".join(parse_errors) or "Year/Month and populated numeric fields parse successfully")
    duplicate_keys = [key for key, count in Counter(keys).items() if count > 1]
    record("raw_unique_months", not duplicate_keys, f"Duplicate Year/Month keys: {duplicate_keys}")
    ordered_keys = sorted(keys)
    expected_keys = [(_month_idx // 12, _month_idx % 12 + 1) for _month_idx in range(_month_index(*ordered_keys[0]), _month_index(*ordered_keys[-1]) + 1)] if ordered_keys else []
    gaps = sorted(set(expected_keys) - set(ordered_keys))
    extras = sorted(set(ordered_keys) - set(expected_keys))
    record("raw_monthly_continuity", not gaps and not extras and len(keys) == len(expected_keys), f"Rows={len(raw_rows)}; gaps={gaps}; unexpected keys={extras}")
    record("raw_missingness_reported", True, f"Missing values by field: {dict(raw_missing)}")

    processed_errors: list[str] = []
    processed_keys: list[tuple[int, int]] = []
    for line, row in enumerate(processed_rows, start=2):
        try:
            year, month = int(row["Year"]), int(row["Month"])
            expected_date = date(year, month, 1).isoformat()
            if row.get("Date") != expected_date:
                processed_errors.append(f"processed line {line}: Date={row.get('Date')!r}, expected {expected_date}")
            processed_keys.append((year, month))
            for column in NUMERIC_COLUMNS:
                value = (row.get(column) or "").strip()
                if not value:
                    processed_errors.append(f"processed line {line}: {column} is blank")
                else:
                    float(value)
        except (KeyError, TypeError, ValueError) as exc:
            processed_errors.append(f"processed line {line}: {exc}")
    record("processed_types_and_dates", not processed_errors, "; ".join(processed_errors) or "Processed numeric fields and derived Date parse and match Year/Month")
    record("processed_keys_match_raw", Counter(processed_keys) == Counter(keys), f"Raw rows={len(keys)}; processed rows={len(processed_keys)}")
    return {"status": "PASS" if all(item["status"] == "PASS" for item in checks) else "FAIL", "raw_file": str(raw_path), "processed_file": str(processed_path), "raw_rows": len(raw_rows), "processed_rows": len(processed_rows), "raw_missing_by_column": dict(raw_missing), "checks": checks}

def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Nigeria inflation source and processed CSV files.")
    parser.add_argument("--raw", type=Path, default=Path("data/NigeriaInflationRates.csv"))
    parser.add_argument("--processed", type=Path, default=Path("data/processed/cleaned_inflation_data.csv"))
    parser.add_argument("--report", type=Path, default=None, help="Optional JSON report output path.")
    args = parser.parse_args()
    report = validate_datasets(args.raw, args.processed)
    rendered = json.dumps(report, indent=2)
    print(rendered)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["status"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
