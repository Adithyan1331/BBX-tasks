from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import pandas as pd


HERE = Path(__file__).resolve().parent
RAW_PATH = HERE / "messy_sales.csv"
CLEAN_PATH = HERE / "cleaned_sales.csv"
PIVOT_PATH = HERE / "pivot_summary.csv"
LONG_PATH = HERE / "sales_long.csv"

CATEGORIES = ("Electronics", "Home", "Office", "Accessories")
CHANNELS = ("Online", "Store", "Partner")
REGIONS = ("North", "South", "East", "West")


def build_messy_dataset(path: Path) -> None:
    """Create the fixed, intentionally corrupted teaching dataset."""
    rows: list[dict[str, object]] = []
    start = date(2025, 1, 3)

    for number in range(1, 121):
        index = number - 1
        channel = CHANNELS[index % len(CHANNELS)]
        category = CATEGORIES[index % len(CATEGORIES)]
        quantity = 1 + (index * 7) % 5
        unit_price = round(12.5 + (index * 37 % 900) / 10, 2)

        if number == 25:
            quantity, unit_price = 5, 320.0
        elif number == 40:
            quantity, unit_price = 4, 150.0
        elif number == 75:
            quantity, unit_price = 5, 260.0

        total = round(quantity * unit_price, 2)
        amount_text = f"${total:,.2f}"
        if number == 10:
            amount_text = "$99,999.00"
        elif number == 90:
            amount_text = "-$500.00"
        elif number == 55:
            amount_text = "not recorded"

        age: object = 18 + (index * 7) % 55
        if (channel == "Online" and (index // 3) % 3 != 0) or (
            channel != "Online" and number % 29 == 0
        ):
            age = ""

        region: object = REGIONS[index % len(REGIONS)]
        if number in {8, 31, 54, 77, 100, 118}:
            region = ""

        category_variants = {
            0: category.upper(),
            1: f" {category.lower()} ",
            2: category,
        }
        category_text = category_variants[index % 3]

        order_date = (start + timedelta(days=2 * index)).isoformat()
        if number == 6:
            order_date = "2025-02-30"
        elif number == 44:
            order_date = "not-a-date"
        elif number == 87:
            order_date = ""

        rows.append(
            {
                "order_id": f"ORD-{number:04d}",
                "order_date": order_date,
                "category": category_text,
                "channel": channel,
                "customer_age": age,
                "region": region,
                "quantity": quantity,
                "unit_price": f"${unit_price:,.2f}",
                "order_total": amount_text,
            }
        )

    # Three exact retransmissions and one same-key replay with cosmetic drift.
    rows.extend([dict(rows[index]) for index in (6, 41, 104)])
    replay = dict(rows[29])
    replay["category"] = str(replay["category"]).swapcase()
    rows.append(replay)
    pd.DataFrame(rows).to_csv(path, index=False)


def parse_currency(values: pd.Series) -> pd.Series:
    cleaned = (
        values.astype("string")
        .str.replace(r"[$,]", "", regex=True)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate and clean a deliberately messy sales dataset."
    )
    parser.add_argument(
        "--regenerate",
        action="store_true",
        help="Replace the source CSV with its deterministic, intentionally messy version.",
    )
    args = parser.parse_args()

    if args.regenerate or not RAW_PATH.exists():
        build_messy_dataset(RAW_PATH)
        print(f"Generated source data: {RAW_PATH.name}")

    raw = pd.read_csv(RAW_PATH, keep_default_na=True)
    print(f"\nSource shape: {raw.shape[0]} rows x {raw.shape[1]} columns")
    missing = pd.DataFrame(
        {
            "missing_count": raw.isna().sum(),
            "missing_proportion": raw.isna().mean(),
        }
    )
    print("\nMissingness profile (before cleaning):")
    print(missing.to_string(float_format=lambda value: f"{value:.3f}"))

    worst_column = str(missing["missing_proportion"].idxmax())
    print(
        f"\nWorst missingness: {worst_column} "
        f"({int(missing.loc[worst_column, 'missing_count'])} / {len(raw)}, "
        f"{missing.loc[worst_column, 'missing_proportion']:.1%})."
    )

    exact_duplicate_count = int(raw.duplicated().sum())
    print(f"\nExact duplicate rows: {exact_duplicate_count}")
    without_exact = raw.drop_duplicates().copy()
    key_duplicate_mask = without_exact.duplicated("order_id", keep=False)
    key_duplicate_ids = sorted(without_exact.loc[key_duplicate_mask, "order_id"].unique())
    key_duplicate_extras = int(without_exact.duplicated("order_id").sum())
    print(
        f"Business-key duplicates after exact-row removal: "
        f"{key_duplicate_extras} extra row(s), keys={key_duplicate_ids}"
    )
    df = without_exact.drop_duplicates("order_id", keep="first").copy()

    original_dates = df["order_date"].copy()
    parsed_dates = pd.to_datetime(original_dates, errors="coerce")
    failed_date_mask = original_dates.notna() & parsed_dates.isna()
    failed_date_values = original_dates.loc[failed_date_mask].unique().tolist()
    missing_date_count = int(original_dates.isna().sum())
    print(
        f"\nDate parse failures (nonblank): {int(failed_date_mask.sum())}; "
        f"inspected values={failed_date_values}"
    )
    print(f"Blank dates: {missing_date_count}; all unparseable dates are excluded.")
    df["order_date"] = parsed_dates
    invalid_date_mask = df["order_date"].isna()
    print(f"Rows removed for missing/impossible dates: {int(invalid_date_mask.sum())}")
    df = df.loc[~invalid_date_mask].copy()

    original_total = df["order_total"].copy()
    parsed_total = parse_currency(original_total)
    failed_total_mask = original_total.notna() & parsed_total.isna()
    failed_total_values = original_total.loc[failed_total_mask].unique().tolist()
    print(
        f"\nOrder-total parse failures (nonblank): {int(failed_total_mask.sum())}; "
        f"inspected values={failed_total_values}"
    )
    df["order_total"] = parsed_total
    original_unit_price = df["unit_price"].copy()
    parsed_unit_price = parse_currency(original_unit_price)
    failed_unit_price_mask = original_unit_price.notna() & parsed_unit_price.isna()
    print(
        f"Unit-price parse failures (nonblank): "
        f"{int(failed_unit_price_mask.sum())}; inspected values="
        f"{original_unit_price.loc[failed_unit_price_mask].unique().tolist()}"
    )
    df["unit_price"] = parsed_unit_price
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")

    observed_totals = df["order_total"].dropna()
    q1 = float(observed_totals.quantile(0.25))
    q3 = float(observed_totals.quantile(0.75))
    iqr = q3 - q1
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr
    iqr_mask = (df["order_total"] < lower_bound) | (df["order_total"] > upper_bound)
    z_scores = (df["order_total"] - observed_totals.mean()) / observed_totals.std(ddof=0)
    z_mask = z_scores.abs() > 3
    iqr_ids = set(df.loc[iqr_mask, "order_id"])
    z_ids = set(df.loc[z_mask, "order_id"])
    union_ids = sorted(iqr_ids | z_ids)
    print(
        f"\nOutlier thresholds on parsed, pre-correction totals: "
        f"IQR=[{lower_bound:.2f}, {upper_bound:.2f}], |z|>3"
    )
    print(f"IQR flags ({len(iqr_ids)}): {sorted(iqr_ids)}")
    print(f"Z-score flags ({len(z_ids)}): {sorted(z_ids)}")
    print(f"Disagreement, IQR-only: {sorted(iqr_ids - z_ids)}")
    print(f"Disagreement, z-score-only: {sorted(z_ids - iqr_ids)}")

    expected_total = (df["quantity"] * df["unit_price"]).round(2)
    correction_mask = df["order_total"].isna() | (
        (df["order_total"] - expected_total).abs() > 0.01
    )
    correction_ids = df.loc[correction_mask, "order_id"].tolist()
    print(
        f"\nTotals corrected/reconstructed from quantity x unit price: "
        f"{len(correction_ids)} row(s), keys={correction_ids}"
    )
    df.loc[correction_mask, "order_total"] = expected_total.loc[correction_mask]

    outlier_decisions = []
    for order_id in union_ids:
        row = df.loc[df["order_id"].eq(order_id)].iloc[0]
        decision = "correct" if bool(correction_mask.loc[row.name]) else "keep"
        reason = (
            "Parsed total conflicted with the retained quantity x unit-price "
            "arithmetic; replaced with the reproducible expected total."
            if decision == "correct"
            else "High/low value is consistent with quantity x unit price; retain "
            "a plausible order rather than winsorizing a real transaction."
        )
        outlier_decisions.append(
            {
                "order_id": order_id,
                "parsed_total": row["order_total"]
                if order_id not in correction_ids
                else original_total.loc[row.name],
                "iqr_flag": order_id in iqr_ids,
                "z_score_flag": order_id in z_ids,
                "decision": decision,
                "reason": reason,
            }
        )
    print("\nDecision for every statistical outlier (source amount shown):")
    print(pd.DataFrame(outlier_decisions).to_string(index=False))

    df["was_missing"] = df["customer_age"].isna()
    df["customer_age"] = pd.to_numeric(df["customer_age"], errors="coerce")
    age_medians = df.groupby("channel")["customer_age"].transform("median")
    df["customer_age"] = df["customer_age"].fillna(age_medians)
    df["customer_age"] = df["customer_age"].fillna(df["customer_age"].median())
    age_missing_filled = int(df["was_missing"].sum())
    missing_regions = int(df["region"].isna().sum())
    df["region"] = df["region"].fillna("Unknown")
    print(
        f"\nAge imputation: {age_missing_filled} missing values filled with "
        "channel medians; was_missing flag retained."
    )
    print(
        f"Region imputation: {missing_regions} missing values "
        "labeled 'Unknown' rather than assigned a guessed region."
    )

    category_before = int(df["category"].nunique(dropna=True))
    category_map = {category.casefold(): category for category in CATEGORIES}
    df["category"] = (
        df["category"]
        .astype("string")
        .str.strip()
        .str.casefold()
        .map(category_map)
    )
    category_after = int(df["category"].nunique(dropna=True))
    print(
        f"\nCategory labels: {category_before} distinct before normalization; "
        f"{category_after} after."
    )

    df["quantity"] = df["quantity"].astype("int64")
    df["customer_age"] = df["customer_age"].round().astype("int64")
    df["order_total"] = df["order_total"].round(2)
    df["unit_price"] = df["unit_price"].round(2)
    df = df.sort_values("order_id").reset_index(drop=True)

    pivot = pd.pivot_table(
        df,
        index="category",
        columns="channel",
        values="order_total",
        aggfunc="sum",
        fill_value=0,
        margins=True,
        margins_name="All",
    )
    long = df.melt(
        id_vars=["order_id", "category"],
        value_vars=["quantity", "order_total"],
        var_name="measure",
        value_name="value",
    )

    assert not df["order_id"].duplicated().any()
    assert df["order_date"].notna().all()
    assert df["order_total"].notna().all()
    assert df["customer_age"].notna().all()
    assert df["category"].nunique() == len(CATEGORIES)
    assert df["was_missing"].dtype == bool

    df.to_csv(CLEAN_PATH, index=False)
    pivot.to_csv(PIVOT_PATH)
    long.to_csv(LONG_PATH, index=False)
    print(f"\nCleaned shape: {df.shape[0]} rows x {df.shape[1]} columns")
    print(f"Final dtypes:\n{df.dtypes.to_string()}")
    print(f"Pivot summary (sum of order_total by category and channel):\n{pivot}")
    print(f"\nMelted long-format shape: {long.shape}")
    print(f"Wrote: {CLEAN_PATH.name}, {PIVOT_PATH.name}, {LONG_PATH.name}")


if __name__ == "__main__":
    main()
