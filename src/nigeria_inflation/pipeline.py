"""Rebuild the committed processed monthly dataset from the raw source.

The transformation mirrors the committed notebook: derive a first-of-month
Date field and linearly interpolate only the three crude-oil series.
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path
from typing import Any

from src.nigeria_inflation.validation import NUMERIC_COLUMNS, SOURCE_COLUMNS, _read_csv

INTERPOLATED_COLUMNS = ("Crude Oil Price", "Production", "Crude Oil Export")
DEFAULT_RAW = Path("data/NigeriaInflationRates.csv")
DEFAULT_PROCESSED = Path("data/processed/cleaned_inflation_data.csv")
DEFAULT_OUTPUT = Path("outputs/generated/cleaned_inflation_data.csv")


def build_processed_rows(raw_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Return rows with derived Date and notebook-compatible linear interpolation."""
    rows = [dict(row) for row in raw_rows]
    for row in rows:
        year, month = int(row["Year"]), int(row["Month"])
        row["Date"] = date(year, month, 1).isoformat()

    for column in INTERPOLATED_COLUMNS:
        observed = [
            (index, float(row[column]))
            for index, row in enumerate(rows)
            if (row.get(column) or "").strip()
        ]
        for index, row in enumerate(rows):
            if (row.get(column) or "").strip():
                continue
            previous = next(((i, value) for i, value in reversed(observed) if i < index), None)
            following = next(((i, value) for i, value in observed if i > index), None)
            if previous is None or following is None:
                raise ValueError(
                    f"Cannot linearly interpolate boundary missing value: "
                    f"row={index}, column={column}"
                )
            left_index, left_value = previous
            right_index, right_value = following
            value = left_value + (right_value - left_value) * (
                (index - left_index) / (right_index - left_index)
            )
            row[column] = repr(value)

    return rows


def _compare_rows(
    generated: list[dict[str, str]], committed: list[dict[str, str]]
) -> list[str]:
    issues: list[str] = []
    if len(generated) != len(committed):
        issues.append(f"row_count: generated={len(generated)}, committed={len(committed)}")
    for index, (new, old) in enumerate(zip(generated, committed), start=2):
        for column in SOURCE_COLUMNS + ["Date"]:
            left, right = (new.get(column) or "").strip(), (old.get(column) or "").strip()
            if column in NUMERIC_COLUMNS and left and right:
                try:
                    if abs(float(left) - float(right)) > 1e-9:
                        issues.append(f"line {index} {column}: generated={left}, committed={right}")
                except ValueError:
                    issues.append(f"line {index} {column}: non-numeric value")
            elif left != right:
                issues.append(f"line {index} {column}: generated={left!r}, committed={right!r}")
    return issues


def run_pipeline(raw_path: Path, output_path: Path) -> dict[str, Any]:
    columns, raw_rows = _read_csv(raw_path)
    if columns != SOURCE_COLUMNS:
        raise ValueError(f"Unexpected source schema: {columns}")
    processed_rows = build_processed_rows(raw_rows)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SOURCE_COLUMNS + ["Date"])
        writer.writeheader()
        writer.writerows(processed_rows)
    return {
        "status": "PASS",
        "raw_rows": len(raw_rows),
        "processed_rows": len(processed_rows),
        "output": str(output_path),
        "interpolated_columns": list(INTERPOLATED_COLUMNS),
        "interpolated_cells": sum(
            1 for row in raw_rows for column in INTERPOLATED_COLUMNS
            if not (row.get(column) or "").strip()
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Rebuild and verify the processed Nigeria inflation dataset.")
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--processed", type=Path, default=DEFAULT_PROCESSED)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true", help="Compare rebuilt rows to the committed processed dataset.")
    parser.add_argument("--report", type=Path, help="Optional JSON report path.")
    args = parser.parse_args()

    _, raw_rows = _read_csv(args.raw)
    generated = build_processed_rows(raw_rows)
    report: dict[str, Any] = {
        "status": "PASS",
        "raw_rows": len(raw_rows),
        "processed_rows": len(generated),
        "interpolated_columns": list(INTERPOLATED_COLUMNS),
        "interpolated_cells": sum(
            1 for row in raw_rows for column in INTERPOLATED_COLUMNS
            if not (row.get(column) or "").strip()
        ),
    }
    if args.check:
        _, committed = _read_csv(args.processed)
        issues = _compare_rows(generated, committed)
        report.update({"status": "FAIL" if issues else "PASS", "comparison_issues": issues})
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=SOURCE_COLUMNS + ["Date"])
            writer.writeheader()
            writer.writerows(generated)
        report["output"] = str(args.output)

    rendered = json.dumps(report, indent=2)
    print(rendered)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
