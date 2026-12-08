from pathlib import Path

import pandas as pd

# Resolve paths relative to the repository, not the working directory.
ROOT_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
VISITATION_FILE = PROCESSED_DIR / "utah_visitation_monthly.parquet"
WEATHER_FILE = PROCESSED_DIR / "utah_weather_monthly.parquet"
OUTPUT_FILE = PROCESSED_DIR / "utah_parks_monthly.parquet"

MONTH_KEYS = ["unit_code", "year", "month"]
PARK_CODES = ["ARCH", "BRCA", "CANY", "CARE", "ZION"]
START_YEAR = 1979
END_YEAR = 2025
LAG_COLUMNS = ["previous_month_mean_temp_f", "previous_month_precipitation_in"]
ENGINEERED_COLUMNS = ["estimated_mean_temp_f", "estimated_relative_humidity_pct"] + LAG_COLUMNS


def validate_month_keys(dataframe, label):
    """Require exactly one observation per expected park-month."""
    missing_columns = set(MONTH_KEYS) - set(dataframe.columns)
    if missing_columns:
        raise ValueError(f"{label}: missing key columns {missing_columns}")

    expected = pd.MultiIndex.from_product(
        [PARK_CODES, range(START_YEAR, END_YEAR + 1), range(1, 13)],
        names=MONTH_KEYS,
    )
    actual = pd.MultiIndex.from_frame(dataframe[MONTH_KEYS])
    missing = expected.difference(actual)
    extra = actual.difference(expected)
    duplicates = int(actual.duplicated().sum())

    if len(missing) or len(extra) or duplicates:
        raise ValueError(
            f"{label}: {len(missing)} missing park-months, "
            f"{len(extra)} unexpected park-months, {duplicates} duplicates."
        )


def merge_monthly_data(visitation, weather):
    """Combine monthly visitation and weather without losing observations."""
    # Validate both inputs before joining.
    validate_month_keys(visitation, "Monthly visitation")
    validate_month_keys(weather, "Monthly weather")

    # Prevent silently creating suffixed columns if the inputs overlap.
    overlapping = (set(visitation.columns) & set(weather.columns)) - set(MONTH_KEYS)
    if overlapping:
        raise ValueError(f"Unexpected overlapping columns: {sorted(overlapping)}")

    # Only the first study month of each park may have missing lagged weather.
    # Require the engineered columns so an outdated processed file is detected.
    missing_features = set(ENGINEERED_COLUMNS) - set(weather.columns)
    if missing_features:
        raise ValueError(f"Missing weather features {sorted(missing_features)}; run clean_weather.py.")
    if weather.drop(columns=LAG_COLUMNS).isna().any().any():
        raise ValueError("Monthly weather contains unexpected missing values.")
    first_month = weather["year"].eq(START_YEAR) & weather["month"].eq(1)
    if not weather[LAG_COLUMNS].isna().eq(first_month, axis=0).all().all():
        raise ValueError("Unexpected missing values in lagged weather features.")

    # An outer join exposes unmatched keys instead of silently dropping rows.
    # The one-to-one validation also guards against accidental row expansion.
    merged = visitation.merge(
        weather,
        on=MONTH_KEYS,
        how="outer",
        validate="one_to_one",
        indicator=True,
    )
    unmatched = merged["_merge"].ne("both")
    if unmatched.any():
        raise ValueError(f"Found {int(unmatched.sum())} unmatched park-months.")

    merged = merged.drop(columns="_merge")
    # Keep all original visitation columns and append the weather variables.
    columns = MONTH_KEYS + [c for c in merged.columns if c not in MONTH_KEYS]
    merged = merged[columns].sort_values(MONTH_KEYS).reset_index(drop=True)
    validate_month_keys(merged, "Final monthly dataset")

    return merged


def build_dataset():
    """Load local processed data, merge, validate, and save the final dataset."""
    visitation = pd.read_parquet(VISITATION_FILE)
    weather = pd.read_parquet(WEATHER_FILE)
    print(f"Monthly visitation shape: {visitation.shape}")
    print(f"Monthly weather shape: {weather.shape}")

    merged = merge_monthly_data(visitation, weather)
    print("All park-month keys match one-to-one.")

    # Report expected first-month lag gaps and any existing missing visitation
    # values without silently imputing or dropping them.
    missing = merged.isna().sum()
    print(f"Missing values: {int(missing.sum())}")
    if missing.any():
        print("Columns containing missing values:")
        print(missing[missing.gt(0)].to_string())

    # Write atomically to preserve an existing valid output if saving fails.
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT_FILE.with_suffix(".tmp.parquet")
    merged.to_parquet(temporary, index=False)
    temporary.replace(OUTPUT_FILE)

    print(f"\nSaved {OUTPUT_FILE}")
    print(f"Shape: {merged.shape}")
    print("Months per park:")
    print(merged.groupby("unit_code").size().to_string())
    print(f"Duplicate park-months: {merged.duplicated(subset=MONTH_KEYS).sum()}")
    print("\nColumns:")
    print(merged.columns.tolist())
    print("\nFirst five rows:")
    print(merged.head())
    return merged


if __name__ == "__main__":
    build_dataset()
