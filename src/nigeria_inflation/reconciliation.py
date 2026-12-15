"""Row-level reconciliation of raw and linearly interpolated processed data."""
from __future__ import annotations
import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

from src.nigeria_inflation.validation import NUMERIC_COLUMNS, SOURCE_COLUMNS, _read_csv

TOLERANCE = 1e-9


def _key(row: dict[str, str]) -> tuple[int, int]:
    return int(row["Year"]), int(row["Month"])


def reconcile_datasets(raw_path: Path, processed_path: Path) -> dict[str, Any]:
    raw_columns, raw_rows = _read_csv(raw_path)
    processed_columns, processed_rows = _read_csv(processed_path)
    issues: list[dict[str, Any]] = []
    imputed: list[dict[str, Any]] = []

    if raw_columns != SOURCE_COLUMNS:
        issues.append({"type": "raw_schema_mismatch", "found": raw_columns})
    if processed_columns != SOURCE_COLUMNS + ["Date"]:
        issues.append({"type": "processed_schema_mismatch", "found": processed_columns})

    raw_by_key = {_key(row): row for row in raw_rows}
    processed_by_key = {_key(row): row for row in processed_rows}
    if len(raw_by_key) != len(raw_rows):
        issues.append({"type": "duplicate_raw_keys"})
    if len(processed_by_key) != len(processed_rows):
        issues.append({"type": "duplicate_processed_keys"})
    missing_processed = sorted(set(raw_by_key) - set(processed_by_key))
    unexpected_processed = sorted(set(processed_by_key) - set(raw_by_key))
    if missing_processed:
        issues.append({"type": "missing_processed_rows", "keys": missing_processed})
    if unexpected_processed:
        issues.append({"type": "unexpected_processed_rows", "keys": unexpected_processed})

    ordered_keys = sorted(raw_by_key)
    for key in sorted(set(raw_by_key) & set(processed_by_key)):
        raw_row, processed_row = raw_by_key[key], processed_by_key[key]
        expected_date = f"{key[0]:04d}-{key[1]:02d}-01"
        if processed_row.get("Date") != expected_date:
            issues.append({"type": "date_mismatch", "key": key, "found": processed_row.get("Date"), "expected": expected_date})

    for column in NUMERIC_COLUMNS:
        for key in sorted(set(raw_by_key) & set(processed_by_key)):
            raw_value = (raw_by_key[key].get(column) or "").strip()
            processed_value = (processed_by_key[key].get(column) or "").strip()
            if not processed_value:
                issues.append({"type": "processed_value_missing", "key": key, "column": column})
                continue
            try:
                actual = float(processed_value)
            except ValueError:
                issues.append({"type": "processed_value_not_numeric", "key": key, "column": column, "value": processed_value})
                continue

            if raw_value:
                try:
                    expected = float(raw_value)
                except ValueError:
                    issues.append({"type": "raw_value_not_numeric", "key": key, "column": column, "value": raw_value})
                    continue
                if not math.isclose(actual, expected, rel_tol=0.0, abs_tol=TOLERANCE):
                    issues.append({"type": "observed_value_changed", "key": key, "column": column, "raw": expected, "processed": actual})
                continue

            # Reproduce pandas linear interpolation for an internal missing point
            # using row position, which is the default linear interpolation used
            # in the original notebook.
            position = ordered_keys.index(key)
            previous = next((i for i in range(position - 1, -1, -1)
                             if (raw_by_key[ordered_keys[i]].get(column) or "").strip()), None)
            following = next((i for i in range(position + 1, len(ordered_keys))
                              if (raw_by_key[ordered_keys[i]].get(column) or "").strip()), None)
            if previous is None or following is None:
                issues.append({"type": "cannot_reproduce_boundary_interpolation", "key": key, "column": column})
                continue
            left = float(raw_by_key[ordered_keys[previous]][column])
            right = float(raw_by_key[ordered_keys[following]][column])
            expected = left + (right - left) * (position - previous) / (following - previous)
            match = math.isclose(actual, expected, rel_tol=0.0, abs_tol=TOLERANCE)
            imputed.append({
                "key": {"year": key[0], "month": key[1]},
                "column": column,
                "method": "linear_interpolation",
                "previous_value": left,
                "next_value": right,
                "expected": expected,
                "processed": actual,
                "status": "PASS" if match else "FAIL",
            })
            if not match:
                issues.append({"type": "interpolation_mismatch", "key": key, "column": column, "expected": expected, "processed": actual})

    return {
        "status": "PASS" if not issues else "FAIL",
        "raw_file": str(raw_path),
        "processed_file": str(processed_path),
        "raw_rows": len(raw_rows),
        "processed_rows": len(processed_rows),
        "imputed_values_reproduced": len(imputed),
        "imputation_details": imputed,
        "issues": issues,
        "tolerance": TOLERANCE,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Reconcile processed monthly data to raw source values and linear interpolation.")
    parser.add_argument("--raw", type=Path, default=Path("data/NigeriaInflationRates.csv"))
    parser.add_argument("--processed", type=Path, default=Path("data/processed/cleaned_inflation_data.csv"))
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args()
    report = reconcile_datasets(args.raw, args.processed)
    rendered = json.dumps(report, indent=2)
    print(rendered)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
