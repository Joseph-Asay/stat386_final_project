from pathlib import Path

import numpy as np
import pandas as pd

# Resolve paths relative to the repository, not the working directory.
ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT_DIR / "data" / "raw" / "utah_weather_monthly.parquet"
VISITATION_FILE = ROOT_DIR / "data" / "processed" / "utah_visitation_monthly.parquet"
OUTPUT_FILE = ROOT_DIR / "data" / "processed" / "utah_weather_monthly.parquet"

PARK_CODES = ["ARCH", "BRCA", "CANY", "CARE", "ZION"]
START_YEAR = 1979
END_YEAR = 2025
GRID_KEYS = ["unit_code", "date", "latitude", "longitude"]
MONTH_KEYS = ["unit_code", "year", "month"]

# Descriptive column names with units where applicable.
# All weather measurements describe the month, not a single day.
RENAME_COLUMNS = {
    "tmax": "avg_daily_high_temp_f",
    "tmin": "avg_daily_low_temp_f",
    "ppt": "total_precipitation_in",
    "ws": "avg_wind_speed_mph",
    "srad": "avg_solar_radiation_w_m2",
    "swe": "snow_water_equivalent_in",
    "vap": "avg_vapor_pressure_kpa",
    "vpd": "avg_vapor_pressure_deficit_kpa",
    "pdsi": "palmer_drought_severity_index",
    "soil": "soil_moisture_in",
    "pet": "potential_evapotranspiration_in",
    "aet": "actual_evapotranspiration_in",
    "def": "climatic_water_deficit_in",
    "q": "runoff_in",
}
WEATHER_VARIABLES = list(RENAME_COLUMNS)
MM_VARIABLES = ["ppt", "swe", "soil", "pet", "aet", "def", "q"]
HUMIDITY_COLUMN = "estimated_relative_humidity_pct"
MEAN_TEMP_COLUMN = "estimated_mean_temp_f"
LAG_COLUMNS = ["previous_month_mean_temp_f", "previous_month_precipitation_in"]


def expected_month_keys():
    """Return the expected park-month combinations for the study period."""
    return pd.MultiIndex.from_product(
        [PARK_CODES, range(START_YEAR, END_YEAR + 1), range(1, 13)],
        names=MONTH_KEYS,
    )


def validate_month_keys(dataframe, label):
    """Check that every expected park-month appears exactly once."""
    missing_columns = set(MONTH_KEYS) - set(dataframe.columns)
    if missing_columns:
        raise ValueError(f"{label}: missing key columns {missing_columns}")

    actual = pd.MultiIndex.from_frame(dataframe[MONTH_KEYS])
    expected = expected_month_keys()
    missing = expected.difference(actual)
    extra = actual.difference(expected)
    duplicates = int(actual.duplicated().sum())

    if len(missing) or len(extra) or duplicates:
        raise ValueError(
            f"{label}: {len(missing)} missing park-months, "
            f"{len(extra)} unexpected park-months, {duplicates} duplicates."
        )


def aggregate_weather(weather):
    """Convert monthly grid-cell weather into one row per park and month."""
    required = GRID_KEYS + WEATHER_VARIABLES
    missing_columns = set(required) - set(weather.columns)
    if missing_columns:
        raise ValueError(f"Raw weather is missing columns: {missing_columns}")

    weather = weather[required].copy()
    weather["date"] = pd.to_datetime(weather["date"], errors="raise")

    # Check the raw data before calculating averages.
    if weather.empty or weather.isna().any().any():
        raise ValueError("Raw weather is empty or contains missing values.")
    if set(weather["unit_code"]) != set(PARK_CODES):
        raise ValueError("Raw weather does not contain exactly the five Utah parks.")
    if weather.duplicated(subset=GRID_KEYS).any():
        raise ValueError("Duplicate park-grid-cell-month observations found.")
    if not np.isfinite(weather[["latitude", "longitude"] + WEATHER_VARIABLES].to_numpy()).all():
        raise ValueError("Raw weather contains non-finite numeric values.")

    # TerraClimate dates represent whole months, labeled by the first day.
    expected_dates = pd.date_range(f"{START_YEAR}-01-01", f"{END_YEAR}-12-01", freq="MS")
    if not weather["date"].isin(expected_dates).all():
        raise ValueError("Raw weather contains unexpected dates.")

    # Every grid cell must have all study months, so the same cells contribute
    # to each park's spatial average throughout the historical period.
    cell_counts = weather.groupby(["unit_code", "latitude", "longitude"]).size()
    if not cell_counts.eq(len(expected_dates)).all():
        raise ValueError("One or more grid cells have incomplete monthly coverage.")

    print("Grid cells per park:")
    print(cell_counts.groupby(level="unit_code").size().to_string())

    # Estimate relative humidity for each grid cell before spatial averaging.
    # RH = 100 * actual vapor pressure / saturation vapor pressure, where
    # saturation vapor pressure = actual vapor pressure + vapor pressure deficit.
    # A ratio of monthly means is an approximation, not measured monthly mean RH.
    saturation = weather["vap"] + weather["vpd"]
    if (weather[["vap", "vpd"]] < 0).any().any() or saturation.le(0).any():
        raise ValueError("Invalid vapor pressure inputs for relative humidity.")
    weather[HUMIDITY_COLUMN] = 100 * weather["vap"] / saturation

    # Take an equal-weight spatial mean across each park's bounding box.
    # Even monthly totals (e.g. precipitation) are averaged across cells,
    # not summed: they are depths per cell, not park-wide volumes.
    monthly = (
        weather.groupby(["unit_code", "date"], as_index=False)[WEATHER_VARIABLES + [HUMIDITY_COLUMN]]
        .mean()
    )

    # Convert temperatures to Fahrenheit, wind to mph, and depths to inches.
    # Keep radiation (W/m2), vapor pressures (kPa), and PDSI in source units.
    monthly[["tmax", "tmin"]] = monthly[["tmax", "tmin"]] * 9 / 5 + 32
    monthly["ws"] = monthly["ws"] * (3600 / 1609.344)
    monthly[MM_VARIABLES] = monthly[MM_VARIABLES] / 25.4

    # Match the keys used in utah_visitation_monthly.parquet.
    monthly["year"] = monthly["date"].dt.year
    monthly["month"] = monthly["date"].dt.month
    monthly = monthly.rename(columns=RENAME_COLUMNS)
    monthly = monthly[MONTH_KEYS + list(RENAME_COLUMNS.values()) + [HUMIDITY_COLUMN]]
    monthly = monthly.sort_values(MONTH_KEYS).reset_index(drop=True)

    # Verify the final dataset before saving.
    validate_month_keys(monthly, "Processed weather")
    if not np.isfinite(monthly[list(RENAME_COLUMNS.values())].to_numpy()).all():
        raise ValueError("Processed weather contains missing or non-finite values.")

    # Estimate monthly mean temperature from the mean daily high and low.
    monthly[MEAN_TEMP_COLUMN] = (
        monthly["avg_daily_high_temp_f"] + monthly["avg_daily_low_temp_f"]
    ) / 2

    # Rows are sorted and full monthly coverage has already been validated.
    # Shift within each park so December carries into January of the next year,
    # but no values carry from one park into another.
    monthly[LAG_COLUMNS] = monthly.groupby("unit_code")[
        [MEAN_TEMP_COLUMN, "total_precipitation_in"]
    ].shift(1)
    monthly = monthly[MONTH_KEYS + list(RENAME_COLUMNS.values())
                      + [MEAN_TEMP_COLUMN, HUMIDITY_COLUMN] + LAG_COLUMNS]

    # January 1979 has no preceding observation in our study period.
    # Allow missing values only for these first-month lagged features.
    first_month = monthly["year"].eq(START_YEAR) & monthly["month"].eq(1)
    if not monthly[LAG_COLUMNS].isna().eq(first_month, axis=0).all().all():
        raise ValueError("Unexpected missing values in lagged weather features.")
    if not np.isfinite(monthly[[MEAN_TEMP_COLUMN, HUMIDITY_COLUMN]].to_numpy()).all():
        raise ValueError("Non-finite engineered weather features.")
    if not monthly[HUMIDITY_COLUMN].between(0, 100).all():
        raise ValueError("Estimated relative humidity is outside 0–100%.")
    if not np.isfinite(monthly.loc[~first_month, LAG_COLUMNS].to_numpy()).all():
        raise ValueError("Non-finite lagged weather features.")

    return monthly


def clean_weather():
    """Read cached raw weather, aggregate, validate, and save processed data."""
    weather = pd.read_parquet(RAW_FILE)
    visitation = pd.read_parquet(VISITATION_FILE)
    print(f"Raw weather shape: {weather.shape}")

    # Verify the visitation dataset has the same park-month keys as weather.
    validate_month_keys(visitation, "Monthly visitation")
    monthly = aggregate_weather(weather)
    print("Weather and visitation park-month keys match one-to-one.")

    # Write atomically so an interrupted save does not replace a valid file.
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT_FILE.with_suffix(".tmp.parquet")
    monthly.to_parquet(temporary, index=False)
    temporary.replace(OUTPUT_FILE)

    print(f"\nSaved {OUTPUT_FILE}")
    print(f"Shape: {monthly.shape}")
    print("Months per park:")
    print(monthly.groupby("unit_code").size().to_string())
    print(f"Missing values: {monthly.isna().sum().sum()} (expected first-month lags)")
    print(monthly[LAG_COLUMNS].isna().sum().to_string())
    print(f"Duplicate park-months: {monthly.duplicated(subset=MONTH_KEYS).sum()}")
    print("\nFirst five rows:")
    print(monthly.head())

    return monthly


if __name__ == "__main__":
    clean_weather()
