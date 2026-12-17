# Cleaning log: deliberately messy sales orders

## Reproducibility and scope

`cleaning.py` creates the deterministic teaching input `messy_sales.csv` if it
does not exist, reads it, reports the evidence below, and writes
`cleaned_sales.csv`, `pivot_summary.csv`, and `sales_long.csv`. The source is
synthetic, not a claim about a real retailer. Its known construction lets us
distinguish controlled data-entry errors from legitimate unusual orders. The
script does not silently download or depend on an external dataset.

Run from this directory:

```text
python -m pip install -r requirements.txt
python cleaning.py
```

Use `python cleaning.py --regenerate` to intentionally replace the input with
the original seeded example.

## Missingness profile

Counts and proportions are measured on all 124 raw rows **before** deduplication
or parsing. Proportions use 124 as the denominator.

| Column | Missing count | Proportion |
|---|---:|---:|
| `order_id` | 0 | 0.000 (0.0%) |
| `order_date` | 1 | 0.008 (0.8%) |
| `category` | 0 | 0.000 (0.0%) |
| `channel` | 0 | 0.000 (0.0%) |
| `customer_age` | 30 | 0.242 (24.2%) |
| `region` | 6 | 0.048 (4.8%) |
| `quantity` | 0 | 0.000 (0.0%) |
| `unit_price` | 0 | 0.000 (0.0%) |
| `order_total` | 0 | 0.000 (0.0%) |

`customer_age` is the worst column: 30/124 values are null. The text
`not recorded` in `order_total` is not a CSV null, so it appears in the later
parse-failure audit rather than this raw-null profile.

### Missingness mechanism and implication

For this controlled dataset the age omissions were generated using the observed
`channel`, so the mechanism is **MAR** (missing at random conditional on
observed channel), not MCAR. The raw missing rates support that construction:
Online 27/41 (65.9%), Partner 1/43 (2.3%), and Store 2/40 (5.0%). This makes a
channel-conditioned imputation more defensible than a single overall mean or
median. In an uncontrolled dataset, those rate differences are evidence to
investigate, not proof of MAR: MCAR/MAR cannot generally be distinguished from
observed values alone, and MNAR remains possible.

## Missing-value decisions

* **Age:** After exact/key duplicate removal and dropping invalid-date rows,
  28 ages remained missing. The values are right-skewed integer ages and the
  missingness is deliberately channel-dependent. I filled each with the
  median age of its observed channel, rather than a global mean (sensitive to
  extremes), global median (ignores the known MAR predictor), or row deletion
  (would discard nearly a quarter of otherwise usable records). The script
  retains `was_missing` before filling, so the final table has 28 `True` flags.
* **Region:** Six blanks remain after row filtering. I use the explicit
  `"Unknown"` category instead of mode imputation, which would falsely assign
  the most common region, or dropping rows, which would lose valid orders.
  This preserves both the records and the fact that their regions are
  unknown.
* **When the flag is worth keeping:** It is useful when collection or
  nonresponse itself may predict an outcome, or when downstream analysts need
  to distinguish observed from imputed ages. It is not automatically a
  feature: validate its causal and predictive meaning, subgroup effects, and
  leakage risk before modeling.

## Duplicate decisions

* **Row-level:** Found 3 exact duplicate rows in the 124-row source and removed
  those retransmissions first. They add no new facts.
* **Business key:** After exact-row removal, `order_id` had 1 extra occurrence:
  `ORD-0030`. The dataset defines one row per order (not one row per order
  line), and the replay differs only in category casing. I retained the first
  source occurrence and dropped the replay. A business-key collision is more
  consequential than a repeated row because it could inflate order counts and
  sales; in a real system, conflicting fields or a line-item grain would need
  investigation rather than automatic deletion.
* **Row counts:** 124 source rows - 3 exact copies - 1 repeated key = 120
  candidate orders before date validation.

## Parsing and dtype decisions

* **Dates:** `order_date` is parsed with `pd.to_datetime(..., errors="coerce")`.
  Two nonblank values failed: `2025-02-30` (impossible calendar date) and
  `not-a-date`. I inspected both and did not guess intended dates. One more
  value was blank. All three rows were excluded because an order without a
  defensible date cannot be placed in time-based summaries. This leaves 117
  rows.
* **Currency stored as text:** Currency symbols and grouping commas are
  removed before `pd.to_numeric(..., errors="coerce")` converts `order_total`
  and `unit_price`. One nonblank order total failed: `not recorded`; it was
  inspected and reconstructed from the available `quantity × unit_price`.
  Unit-price parse failures: zero. The raw total was retained long enough to
  inspect failures and compare parsed amounts before corrections.
* **Resulting types:** `order_date` is datetime; `quantity` and imputed
  `customer_age` are integers; `unit_price` and `order_total` are numeric;
  `was_missing` is boolean. No invalid dates or missing required numeric
  outputs remain.

## Categorical normalization

Before normalization, `category` had 12 distinct labels because the four
intended categories used inconsistent capitalization and surrounding spaces.
I stripped whitespace, case-folded for matching, and mapped to the four
canonical labels: Electronics, Home, Office, and Accessories. The count is
now 4. This combines formatting variants without merging genuinely different
categories; missing category labels were not invented or silently filled.

## Outlier audit and decisions

Detection ran on parsed order totals after duplicate/date filtering but before
correcting source values. IQR bounds are **-209.51 to 542.59** (1.5 × IQR);
the z-score cutoff is **absolute z > 3**. Results:

* IQR flagged 5 orders: `ORD-0010`, `ORD-0025`, `ORD-0040`, `ORD-0075`, and
  `ORD-0090`.
* Z-score flagged 1: `ORD-0010`.
* Disagreement: IQR-only `ORD-0025`, `ORD-0040`, `ORD-0075`, `ORD-0090`;
  z-score-only: none.

The extremely large `$99,999` contaminates the mean and standard deviation,
making the z-score rule insensitive to less extreme values. IQR's quartiles
are more robust here, but a statistical flag is a prompt to inspect—not a
reason by itself to delete or cap a value.

| Order | Source total | IQR | Z-score | Decision and reason |
|---|---:|:---:|:---:|---|
| `ORD-0010` | `$99,999.00` | Yes | Yes | **Correct** to quantity × unit price. The source total conflicts with the known retained components; it is a deliberately injected entry error. |
| `ORD-0025` | `$1,600.00` | Yes | No | **Keep.** Quantity × unit price agrees; this is a legitimate high-value order, not a data error to cap. |
| `ORD-0040` | `$600.00` | Yes | No | **Keep.** Components agree and there is no evidence this unusual value is erroneous. |
| `ORD-0075` | `$1,300.00` | Yes | No | **Keep.** Components agree; dropping or winsorizing would erase a plausible large order. |
| `ORD-0090` | `-$500.00` | Yes | No | **Correct** to quantity × unit price. A negative sale conflicts with the retained positive quantity and price. |

I neither cap nor drop any statistically flagged order: no evidence supports
altering the three internally consistent high sales. Separately, the
unparseable `ORD-0055` total was reconstructed from quantity × unit price; it
was not part of either numeric outlier set because it could not be parsed.
These component checks are trusted because the example deliberately corrupts
only the total field. In production, independently verify source transactions
before treating arithmetic agreement as ground truth.

## Reshaping and outputs

`pivot_table` sums `order_total` by canonical `category` and `channel`, with
row/column totals, for a comparable sales summary. `melt` converts the
`quantity` and `order_total` measures into `measure`/`value` rows keyed by
order and category: 117 orders become 234 long-format rows. The script writes
both outputs as CSVs and asserts unique order keys, valid dates, complete
numeric fields, four canonical categories, and a boolean missingness flag.

## You have a column that is 40% missing. Walk me through your options. (200 words)

A column that is 40% missing is not automatically disposable or safely imputable. First, quantify missingness by row and subgroup, inspect collection history, timing, and related variables, and ask domain owners how values go missing. MCAR is difficult to establish; MAR is plausible when missingness tracks observed predictors; MNAR needs sensitivity analysis or external evidence because the missing value itself may drive nonresponse. If the column is redundant, low-value, or too sparse for the intended use, drop it and document the lost coverage. Otherwise, retain it: use a meaningful “Unknown” level for categorical data only when absence is informative, or impute numeric values with a robust median or a model conditioned on relevant predictors. Multiple imputation can reflect uncertainty better than a single fill. Add a missingness indicator when absence may carry signal, while checking that it does not encode process bias or leak outcomes. Consider models that handle missing values natively. Compare complete-case, imputed, and indicator-based results; assess subgroup performance and plausible MNAR scenarios. Fit imputers only on training folds to prevent leakage, preserve the original column, and report sensitivity. If decisions are high-stakes, collect missing values prospectively or defer use rather than disguising uncertainty with a convenient average.
