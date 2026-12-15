# Nigeria Inflation Intelligence Platform — Data Dictionary

## Source dataset

| Attribute | Contract |
|---|---|
| File | `data/NigeriaInflationRates.csv` |
| Grain | One observation per calendar month |
| Source fields | 12 |
| Records currently observed | 198 |
| Coverage currently observed | 2008-01 through 2024-06 |
| Natural key | `Year` + `Month` |
| Date convention | First day of each represented month |
| Source missingness observed | Three blank values, all in April 2023: Crude Oil Price, Production, Crude Oil Export |

This contract describes the committed source file at the baseline revision. Re-run validation whenever the source file changes. Do not silently impute, drop, or replace source values.

## Field definitions

The source CSV supplies field names and values but does not provide formal metadata for units, source methodology, geographic coverage beyond the project context, or statistical definitions. Those details are deliberately marked as unspecified rather than inferred.

| Field | Type | Meaning / interpretation | Unit / metadata |
|---|---|---|---|
| `Year` | Integer | Calendar year of observation | Year |
| `Month` | Integer | Calendar month of observation | 1–12 |
| `Inflation_Rate` | Numeric | Inflation rate reported for the observation month | Unit and calculation basis not specified in source file |
| `Crude Oil Price` | Numeric, nullable in raw source | Crude oil price series associated with the observation month | Currency, benchmark and price basis not specified |
| `Production` | Numeric, nullable in raw source | Crude oil production series | Unit and measurement basis not specified |
| `Crude Oil Export` | Numeric, nullable in raw source | Crude oil export series | Unit and measurement basis not specified |
| `CPI_Food` | Numeric | Food consumer price index series | Index base and methodology not specified |
| `CPI_Energy` | Numeric | Energy consumer price index series | Index base and methodology not specified |
| `CPI_Health` | Numeric | Health consumer price index series | Index base and methodology not specified |
| `CPI_Transport` | Numeric | Transport consumer price index series | Index base and methodology not specified |
| `CPI_Communication` | Numeric | Communication consumer price index series | Index base and methodology not specified |
| `CPI_Education` | Numeric | Education consumer price index series | Index base and methodology not specified |

## Processed dataset

`data/processed/cleaned_inflation_data.csv` contains the 12 source fields plus `Date`, represented as ISO `YYYY-MM-DD` and derived from `Year` and `Month` using the first day of the month.

At the baseline revision, the processed file has the same 198 monthly records and contains numeric replacements for the three raw blanks at 2023-04:
- Crude Oil Price: 79.005
- Production: 1.23
- Crude Oil Export: 0.78

These are processed values, not source observations. The committed notebook documents the use of `df[columns_to_fill].interpolate(method="linear")`. An independent row-position linear interpolation check reproduces all three processed values exactly: Crude Oil Price 79.005, Production 1.23, and Crude Oil Export 0.78. They remain imputed values and must be identified as such in downstream analysis; they are not source observations.

## Validation rules

1. Required source columns must match the 12-field schema above.
2. Year and Month must be valid integers; Month must be 1–12.
3. Year/Month must be unique.
4. Monthly observations must be continuous from the first through last month.
5. Numeric fields must parse as numbers when populated.
6. Raw source missingness is reported, not silently filled.
7. Processed `Date` must equal the first day of the corresponding Year/Month.
8. Processed and raw rows must reconcile by Year/Month. Differences in values must be explicitly reported; the three baseline imputed values must not be mistaken for exact source matches.
9. Any unexpected missingness, additional rows, schema changes, duplicate keys, or date gaps must fail validation.

## Baseline file fingerprints

| File | Git blob SHA at baseline |
|---|---|
| `data/NigeriaInflationRates.csv` | `22048793e5e273713da02dc39abe0c5e5736c7ce` |
| `data/processed/cleaned_inflation_data.csv` | `f519b4f28bedb2bf92ca5b022eb95a75800efb7e` |

Update this section only when the source or processed data version is deliberately changed and reviewed.
