"""Deterministic headline-inflation analytical metrics for regression QA.

This module extracts the small, stable analytical core used by the notebook's
headline summary and correlation checks. It deliberately fails on missing or
non-numeric inputs rather than silently dropping observations.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.nigeria_inflation.validation import _read_csv

DEFAULT_SOURCE = Path("data/NigeriaInflationRates.csv")
CORRELATION_FIELDS = {
    "correlation_with_cpi_food": "CPI_Food",
    "correlation_with_cpi_transport": "CPI_Transport",
    "correlation_with_cpi_health": "CPI_Health",
}


def _pearson(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or len(left) < 2:
        raise ValueError("Pearson correlation requires equal-length series with at least two values")
    left_mean = sum(left) / len(left)
    right_mean = sum(right) / len(right)
    numerator = sum((x - left_mean) * (y - right_mean) for x, y in zip(left, right))
    left_ss = sum((x - left_mean) ** 2 for x in left)
    right_ss = sum((y - right_mean) ** 2 for y in right)
    denominator = math.sqrt(left_ss * right_ss)
    if denominator == 0:
        raise ValueError("Pearson correlation is undefined for a constant series")
    return numerator / denominator


def _numeric_column(rows: list[dict[str, str]], column: str) -> list[float]:
    values: list[float] = []
    for line, row in enumerate(rows, start=2):
        raw = (row.get(column) or "").strip()
        if not raw:
            raise ValueError(f"Missing value in analytical field {column!r} at CSV line {line}")
        try:
            value = float(raw)
        except ValueError as exc:
            raise ValueError(f"Non-numeric value in {column!r} at CSV line {line}: {raw!r}") from exc
        if not math.isfinite(value):
            raise ValueError(f"Non-finite value in {column!r} at CSV line {line}: {raw!r}")
        values.append(value)
    return values


def build_analytical_report(source_path: Path = DEFAULT_SOURCE) -> dict[str, Any]:
    columns, rows = _read_csv(source_path)
    required = {"Year", "Month", "Inflation_Rate", *CORRELATION_FIELDS.values()}
    missing_columns = sorted(required - set(columns))
    if missing_columns:
        raise ValueError(f"Source is missing analytical columns: {missing_columns}")
    if not rows:
        raise ValueError("Source dataset contains no observations")

    inflation = _numeric_column(rows, "Inflation_Rate")
    mean = sum(inflation) / len(inflation)
    sample_std = math.sqrt(sum((value - mean) ** 2 for value in inflation) / (len(inflation) - 1))

    first = rows[0]
    last = rows[-1]
    correlations = {
        report_key: _pearson(inflation, _numeric_column(rows, source_column))
        for report_key, source_column in CORRELATION_FIELDS.items()
    }
    return {
        "source_file": str(source_path),
        "record_count": len(rows),
        "coverage": {
            "start": f"{int(first['Year']):04d}-{int(first['Month']):02d}",
            "end": f"{int(last['Year']):04d}-{int(last['Month']):02d}",
        },
        "metrics": {
            "inflation_rate": {
                "count": len(inflation),
                "mean": mean,
                "minimum": min(inflation),
                "maximum": max(inflation),
                "sample_std_dev": sample_std,
            },
            **correlations,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Calculate deterministic headline inflation analytical metrics.")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args()
    report = build_analytical_report(args.source)
    rendered = json.dumps(report, indent=2)
    print(rendered)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
