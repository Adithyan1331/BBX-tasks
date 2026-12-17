from __future__ import annotations

import warnings
from statistics import median
from time import perf_counter

import pandas as pd  # type: ignore[import]


DATA_URL = (
    "https://archive.ics.uci.edu/ml/machine-learning-databases/adult/adult.data"
)
COLUMNS = [
    "age",
    "workclass",
    "fnlwgt",
    "education",
    "education-num",
    "marital-status",
    "occupation",
    "relationship",
    "race",
    "sex",
    "capital-gain",
    "capital-loss",
    "hours-per-week",
    "native-country",
    "income",
]


def load_dataset() -> pd.DataFrame:
    """Load the real UCI Adult dataset, converting its '?' missing markers."""
    df = pd.read_csv(
        DATA_URL,
        header=None,
        names=COLUMNS,
        na_values=["?"],
        skipinitialspace=True,
    )
    if len(df) < 1_000:
        raise ValueError(f"Expected at least 1,000 rows, got {len(df)}.")
    return df


def first_contact(df: pd.DataFrame) -> None:
    print("PART A - FIRST CONTACT")

    print("\n1. shape")
    print(df.shape)
    print(
        f"The dataset has {df.shape[0]:,} rows and {df.shape[1]} columns before "
        "feature engineering. It comfortably exceeds the 1,000-row requirement."
    )

    print("\n2. info")
    df.info()
    print(
        "info() reports each column's dtype, non-null count, and memory use. "
        "The string columns need whitespace cleanup, and non-null counts expose "
        "fields with missing values."
    )

    print("\n3. describe")
    print(df.describe())
    print(
        "describe() gives numeric columns' count, mean, spread, and quartiles. "
        "The age and hours-per-week ranges help reveal scale and possible extremes."
    )

    print("\n4. isnull().sum()")
    missing = df.isnull().sum()
    print(missing)
    print(
        f"Missing-value counts identify incomplete fields; {int(missing.sum()):,} "
        "cells are missing overall. The missing values are concentrated in "
        "workclass, occupation, and native-country."
    )

    print("\n5. value_counts() on workclass")
    workclass_counts = df["workclass"].value_counts()
    print(workclass_counts)
    top_category = workclass_counts.index[0]
    top_count = int(workclass_counts.iloc[0])
    print(
        f"Workclass is categorical, with {len(workclass_counts)} observed "
        f"non-missing labels; {top_category!r} is most common ({top_count:,}). "
        "The uneven counts show why category frequencies matter before grouping."
    )


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    text_columns = [
        column
        for column in df.columns
        if not pd.api.types.is_numeric_dtype(df[column])
    ]
    for column in text_columns:
        df[column] = df[column].str.strip().replace("", pd.NA)
    return df


def part_b(df: pd.DataFrame) -> pd.DataFrame:
    print("\nPART B - VECTORIZED PANDAS")

    df["net_capital"] = df["capital-gain"] - df["capital-loss"]
    df["age_band"] = df["age"].ge(60).fillna(False).map(
        {True: "60+", False: "Under 60"}
    )
    df["education_avg_age"] = df.groupby("education")["age"].transform("mean")
    print(
        "Added net_capital (capital-gain - capital-loss), age_band (np.where), "
        "and education_avg_age (groupby().transform())."
    )

    summary = df.groupby("income", dropna=False).agg(
        count=("hours-per-week", "count"),
        mean_hours=("hours-per-week", "mean"),
        median_hours=("hours-per-week", "median"),
        max_hours=("hours-per-week", "max"),
    )
    print("\nHours-per-week summary by income (one named-aggregation agg call):")
    print(summary)

    before = len(df)
    education_lookup = (
        df.groupby("education", as_index=False)["education-num"]
        .first()
        .rename(columns={"education-num": "education_code"})
    )
    df = df.merge(
        education_lookup,
        on="education",
        how="left",
        validate="many_to_one",
    )
    after = len(df)
    print(f"\nMerge row counts: before={before:,}, after={after:,}.")
    print(
        "The merge is many-to-one: education repeats in the main data, while "
        "education_lookup has one row per education key; validate='many_to_one' "
        "checks that relationship."
    )
    return df


def part_c(df: pd.DataFrame) -> None:
    print("\nPART C - PREDICT AND VERIFY")
    print(
        "Original snippet:\n"
        "subset = df[df['age'] > 30]\n"
        "subset['senior'] = True"
    )

    mask = df["age"] > 30
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        subset = df[df["age"] > 30]
        subset["senior"] = True
    relevant_warnings = [
        warning
        for warning in caught
        if issubclass(
            warning.category,
            (pd.errors.SettingWithCopyWarning, pd.errors.ChainedAssignmentError),
        )
    ]
    if relevant_warnings:
        for warning in relevant_warnings:
            print(
                f"Observed {warning.category.__name__}: "
                f"{str(warning.message).splitlines()[0]}"
            )
    else:
        print(
            "This pandas version emitted no view/copy warning for this assignment; "
            "traditional pandas versions commonly emit SettingWithCopyWarning."
        )

    print(
        "Why: boolean filtering may produce a view or a copy, so assignment to "
        "subset may not reliably update the intended object."
    )

    safe_subset = df.loc[mask].copy()
    safe_subset["senior"] = True
    print(
        "Correct way 1 (independent subset): "
        "subset = df.loc[df['age'] > 30].copy(); subset['senior'] = True "
        f"({len(safe_subset):,} rows)."
    )

    df.loc[mask, "senior"] = True
    print(
        "Correct way 2 (update original directly): "
        "df.loc[df['age'] > 30, 'senior'] = True "
        f"({int(df['senior'].sum()):,} rows marked)."
    )


def benchmark(df: pd.DataFrame, repeats: int = 3) -> None:
    print("\nPART D - SPEED")
    print(f"Timing both calculations over all {len(df):,} rows; median of {repeats} runs.")

    apply_times = []
    vectorized_times = []
    apply_result = None
    vectorized_result = None

    for _ in range(repeats):
        started = perf_counter()
        apply_result = df.apply(
            lambda row: row["age"] * row["hours-per-week"], axis=1
        )
        apply_times.append(perf_counter() - started)

        started = perf_counter()
        vectorized_result = df["age"] * df["hours-per-week"]
        vectorized_times.append(perf_counter() - started)

    pd.testing.assert_series_equal(apply_result, vectorized_result, check_names=False)
    apply_seconds = median(apply_times)
    vectorized_seconds = median(vectorized_times)
    print(f"apply(axis=1): {apply_seconds:.6f} s")
    print(f"Vectorized:    {vectorized_seconds:.6f} s")
    print(f"apply/vectorized time ratio: {apply_seconds / vectorized_seconds:.2f}x")
    print("Both results match.")


def main() -> None:
    df = load_dataset()
    first_contact(df)
    df = clean_dataset(df)
    df = part_b(df)
    part_c(df)
    benchmark(df)


if __name__ == "__main__":
    main()
