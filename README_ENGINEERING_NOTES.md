# Engineering baseline and implementation notes

## Verified repository baseline

- Source dataset: `data/NigeriaInflationRates.csv` (198 records, 12 columns).
- Processed dataset: `data/processed/cleaned_inflation_data.csv` (198 records, 13 columns).
- Monthly coverage: January 2008 through June 2024.
- Natural key: `Year` + `Month`; the baseline has no duplicate keys or missing months.
- The raw source contains three blank cells, all in April 2023: Crude Oil Price, Production and Crude Oil Export.
- The committed notebook derives a first-of-month `Date` and applies `interpolate(method="linear")` to those three crude-oil columns.
- Independently reproduced April 2023 values: Crude Oil Price 79.005, Production 1.23 and Crude Oil Export 0.78. These are interpolated estimates, not observed source values.
- The committed notebook is the earlier analysis notebook. The newer expanded notebook and Power BI export bundle are not yet committed to this repository branch.

## Engineering components

- `docs/data_dictionary.md`: source schema, field metadata limitations, transformation contract and baseline fingerprints.
- `src/nigeria_inflation/validation.py`: schema, numeric parsing, unique monthly key, continuity, source missingness, processed date and key checks.
- `src/nigeria_inflation/reconciliation.py`: row-level raw-to-processed comparison, including independent interpolation reproduction.
- `src/nigeria_inflation/pipeline.py`: deterministic rebuild of the processed dataset from raw source, matching the committed notebook transformation.
- `tests/test_validation.py`, `tests/test_reconciliation.py`, `tests/test_pipeline.py`: positive and deliberate failure-case coverage.
- `src/nigeria_inflation/analytics.py`: reusable, deterministic calculation of headline-inflation descriptive metrics and Pearson correlations; rejects missing, non-numeric and non-finite analytical inputs.
- `tests/fixtures/analytical_golden.json` and `tests/test_analytical_golden.py`: source-fingerprinted regression checks for inflation descriptive statistics and CPI Food/Transport/Health correlations through the reusable analytics module.
- `.github/workflows/data-quality.yml`: automated checks on Python 3.12 and 3.13, including pipeline reproduction, raw-to-processed reconciliation and analytical report generation. JSON quality reports are uploaded as workflow artifacts.

## Run locally

From the repository root:

```bash
python -m unittest discover -s tests -v
python -m src.nigeria_inflation.validation
python -m src.nigeria_inflation.pipeline --check
python -m src.nigeria_inflation.reconciliation
python -m src.nigeria_inflation.analytics
```

To generate a fresh processed CSV without overwriting the committed file:

```bash
python -m src.nigeria_inflation.pipeline --output outputs/generated/cleaned_inflation_data.csv
```

The validator reports source missingness instead of silently filling it. The pipeline only interpolates the three documented crude-oil columns. Its `--check` mode rebuilds the output in memory and compares it with the committed processed dataset. The reconciler independently checks row keys, derived dates, all observed numeric values and the three baseline interpolated values.

## Remaining engineering gates

1. Add a complete, reproducible analytical pipeline for the expanded regime, correlation, lag and forecast outputs once the current cleaned notebook and Power BI export bundle are committed or otherwise supplied.
2. Extend the reusable analytical pipeline to the regime, lag and forecast outputs, then reconcile all ten Power BI export tables against approved Python outputs.
3. Add quality and exception report examples, including a deliberately corrupted dataset run.
4. Replace the public-facing EDA-centric README with the production-product narrative after the end-to-end pipeline is stable.
5. Add architecture/data-flow documentation and a reproducible demonstration guide.
