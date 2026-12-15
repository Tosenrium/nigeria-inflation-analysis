# Engineering baseline and implementation notes

## Verified baseline

- Default branch at inspection: `main`.
- Source: `data/NigeriaInflationRates.csv` (198 records, 12 columns).
- Processed file: `data/processed/cleaned_inflation_data.csv` (198 records, 13 columns).
- Date coverage: January 2008 through June 2024.
- Natural key: Year + Month; no duplicate month keys observed.
- Raw source contains exactly three blank cells: Crude Oil Price, Production and Crude Oil Export, all for April 2023.
- The processed file contains values for those three cells (79.005, 1.23 and 0.78 respectively). The repository does not currently document the imputation method, so these values are treated as unverified imputed values.
- The committed notebook is the earlier EDA-oriented notebook. It is preserved unchanged.

## First engineering increment

- `docs/data_dictionary.md`: source schema, metadata limitations, processing contract and baseline fingerprints.
- `src/nigeria_inflation/validation.py`: standard-library validation CLI for schemas, numeric parsing, unique months, monthly continuity, raw missingness, processed dates and key reconciliation.
- `tests/test_validation.py`: positive case plus duplicate, missing-month and invalid-derived-date failure cases.\n- `src/nigeria_inflation/reconciliation.py`: row-by-row comparison of every observed numeric value plus independent reproduction of internal linear interpolation.\n- `tests/test_reconciliation.py`: positive reconciliation and deliberate observed-value/interpolation corruption cases.\n- `tests/fixtures/analytical_golden.json` and `tests/test_analytical_golden.py`: source-fingerprinted regression checks for headline inflation descriptive statistics and correlations with Food, Transport and Health CPI.

## Run locally

From the repository root:

```bash
python -m unittest discover -s tests -v
python -m src.nigeria_inflation.validation\npython -m src.nigeria_inflation.reconciliation
```

The validator reports source missingness rather than silently filling it. The reconciler checks every processed numeric value against its raw source counterpart, then independently reproduces values at source-missing positions using the notebook's documented linear interpolation method. It also checks the derived Date field and row keys.

## Remaining engineering gates

1. Document and independently reproduce the transformation that generated the processed CSV.
2. Add strict row-by-row reconciliation with an explicit approved imputation policy.
3. Establish analytical golden files from the latest verified notebook outputs.
4. Add CI and a deliberate bad-data demonstration.
5. Replace the EDA-centric README with the production-product narrative after the engineering workflow is stable.
