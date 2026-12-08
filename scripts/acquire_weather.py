from pathlib import Path
from hashlib import sha256
from time import perf_counter

import numpy as np
import pandas as pd
import xarray as xr

# Resolve paths relative to the repository, not the working directory.
ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw"
PROC_DIR = ROOT_DIR / "data" / "processed"
CACHE_DIR = RAW_DIR / "terraclimate_cache"
OUTPUT_FILE = RAW_DIR / "utah_weather_monthly.parquet"

PARK_CODES = ["ARCH", "BRCA", "CANY", "CARE", "ZION"]
START_YEAR = 1979
END_YEAR = 2025

# Use the aggregated historical endpoint from our successful Canyonlands test.
BASE_URL = "http://thredds.northwestknowledge.net:8080/thredds/dodsC/"

# Retain original TerraClimate names and units (no conversion or aggregation).
WEATHER_VARIABLES = [
    "tmax",  # Monthly mean daily maximum temperature (degC)
    "tmin",  # Monthly mean daily minimum temperature (degC)
    "ppt",   # Monthly total precipitation (mm)
    "ws",    # Monthly mean wind speed (m/s)
    "srad",  # Monthly mean solar radiation (W/m2)
    "swe",   # Snow water equivalent at end of month (mm)
    "vap",   # Monthly mean vapor pressure (kPa)
    "vpd",   # Monthly mean vapor pressure deficit (kPa)
    "pdsi",  # Palmer Drought Severity Index (unitless)
    "soil",  # Soil moisture at end of month (mm)
    "pet",   # Monthly total potential evapotranspiration (mm)
    "aet",   # Monthly total actual evapotranspiration (mm)
    "def",   # Monthly total climatic water deficit (mm)
    "q",     # Monthly total runoff (mm)
]
KEY_COLUMNS = ["unit_code", "date", "latitude", "longitude"]

def get_weather_data(unit_code, bounding_box, start_date, end_date, variable):
    """Retrieve one monthly TerraClimate variable for a park's bounding box."""
    south, west, north, east = bounding_box

    # The THREDDS drought index can be named PDSI rather than pdsi.
    remote_names = ["PDSI", "pdsi"] if variable == "pdsi" else [variable]
    for i, remote_name in enumerate(remote_names):
        url = f"{BASE_URL}agg_terraclimate_{remote_name}_1950_CurrentYear_GLOBE.nc"
        try:
            ds = xr.open_dataset(url, engine="netcdf4")
            break
        except OSError:
            if i == len(remote_names) - 1:
                raise

    with ds:
        # Handle either coordinate order and the server's variable capitalization.
        lat_slice = slice(north, south) if ds.lat.values[0] > ds.lat.values[-1] else slice(south, north)
        lon_slice = slice(east, west) if ds.lon.values[0] > ds.lon.values[-1] else slice(west, east)
        data_name = next((name for name in ds.data_vars if name.lower() == variable.lower()), None)
        if data_name is None:
            raise ValueError(f"{variable} not found in {url}")

        # Subset before loading to avoid downloading the global grid.
        subset = ds[data_name].sel(
            lat=lat_slice,
            lon=lon_slice,
            time=slice(start_date, end_date),
        )
        if set(subset.dims) != {"time", "lat", "lon"}:
            raise ValueError(f"Unexpected dimensions for {variable}: {subset.dims}")
        if any(size == 0 for size in subset.sizes.values()):
            raise ValueError(f"Empty TerraClimate subset for {unit_code} {variable}")

        print(f"    Units: {subset.attrs.get('units', 'not specified')} | "
              f"Dimensions: {dict(subset.sizes)}", flush=True)
        weather = subset.to_dataframe(name=variable).reset_index()

    weather = weather.rename(columns={"lat": "latitude", "lon": "longitude", "time": "date"})
    weather.insert(0, "unit_code", unit_code)
    # Keep only the identifying columns and the requested variable.
    return weather[KEY_COLUMNS + [variable]]

def check_visitation_dates(monthly):
    """Verify that each park has exactly one record for every study month."""
    required = ["unit_code", "year", "month"]
    missing_columns = set(required) - set(monthly.columns)
    if missing_columns:
        raise ValueError(f"Monthly visitation is missing columns: {missing_columns}")

    expected = pd.period_range(f"{START_YEAR}-01", f"{END_YEAR}-12", freq="M")
    date_ranges = {}
    problems = []

    for unit_code in PARK_CODES:
        park = monthly.loc[monthly["unit_code"] == unit_code, required].copy()
        if park.empty:
            problems.append(f"{unit_code}: no visitation records")
            continue

        # Validate year and month before converting to calendar dates.
        year = pd.to_numeric(park["year"], errors="raise")
        month = pd.to_numeric(park["month"], errors="raise")
        if (year.isna().any() or month.isna().any()
                or (year % 1 != 0).any() or (month % 1 != 0).any()
                or not month.between(1, 12).all()):
            raise ValueError(f"{unit_code}: invalid visitation year or month")

        dates = pd.to_datetime({"year": year.astype(int),
                                "month": month.astype(int), "day": 1})
        months = pd.PeriodIndex(dates, freq="M")
        actual = months.unique().sort_values()
        missing = expected.difference(actual)
        extra = actual.difference(expected)
        duplicates = int(months.duplicated().sum())

        print(f"{unit_code}: {actual.min()} to {actual.max()} | "
              f"{len(actual)} unique months | {len(missing)} missing | "
              f"{len(extra)} outside range | {duplicates} duplicates")

        if len(missing) or len(extra) or duplicates:
            problems.append(f"{unit_code}: missing={list(map(str, missing))}, "
                            f"extra={list(map(str, extra))}, duplicates={duplicates}")
        else:
            date_ranges[unit_code] = (actual.min().start_time,
                                      actual.max().end_time.normalize())

    if problems:
        raise ValueError("Visitation date checks failed:\n" + "\n".join(problems))

    return date_ranges

def validate_weather(weather, unit_code, bounding_box, start_date, end_date, variables):
    """Check complete, unique monthly observations for every returned grid cell."""
    label = f"{unit_code} {', '.join(variables)}"
    if weather.empty or set(weather.columns) != set(KEY_COLUMNS + variables):
        raise ValueError(f"{label}: empty dataframe or unexpected columns")
    missing = weather.isna().sum()
    if missing.any():
        raise ValueError(f"{label}: missing values:\n{missing[missing > 0]}")
    if not weather["unit_code"].eq(unit_code).all():
        raise ValueError(f"{label}: incorrect unit code")
    if weather.duplicated(subset=KEY_COLUMNS).any():
        raise ValueError(f"{label}: duplicate grid-cell months")
    if not np.isfinite(weather[["latitude", "longitude"] + variables].to_numpy()).all():
        raise ValueError(f"{label}: non-finite numeric values")

    # TerraClimate uses the first day of each month as its time coordinate.
    expected = pd.date_range(start_date, end_date, freq="MS")
    actual = pd.DatetimeIndex(weather["date"].unique()).sort_values()
    if not actual.equals(expected):
        raise ValueError(f"{label}: incomplete or incorrect date coverage")
    counts = weather.groupby(["latitude", "longitude"]).size()
    if not counts.eq(len(expected)).all():
        raise ValueError(f"{label}: some grid cells have missing months")

    # Validate the rectangular grid and bounding-box coordinates (not park polygons).
    south, west, north, east = bounding_box
    if not (weather["latitude"].between(south - 1e-5, north + 1e-5).all()
            and weather["longitude"].between(west - 1e-5, east + 1e-5).all()):
        raise ValueError(f"{label}: coordinates outside the requested bounding box")
    if len(counts) != weather["latitude"].nunique() * weather["longitude"].nunique():
        raise ValueError(f"{label}: incomplete rectangular grid")

def save_parquet(dataframe, path):
    """Write a temporary file first to avoid leaving a partial cache file."""
    temporary = path.with_suffix(".tmp.parquet")
    dataframe.to_parquet(temporary, index=False)
    temporary.replace(path)

def acquire_weather():
    """Download, validate, cache, and combine monthly weather for all five parks."""
    started = perf_counter()
    monthly = pd.read_parquet(PROC_DIR / "utah_visitation_monthly.parquet")
    coordinates = pd.read_parquet(PROC_DIR / "park_coordinates.parquet")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # Confirm complete visitation coverage before making any remote requests.
    print("Checking monthly visitation coverage:")
    date_ranges = check_visitation_dates(monthly)

    # Validate all park bounding boxes before acquisition.
    bbox_columns = ["lat_south", "lon_west", "lat_north", "lon_east"]
    bounding_boxes = {}
    for unit_code in PARK_CODES:
        park = coordinates.loc[coordinates["unit_code"] == unit_code]
        if len(park) != 1:
            raise ValueError(f"Expected exactly one coordinate row for {unit_code}")
        south, west, north, east = [float(park.iloc[0][col]) for col in bbox_columns]
        if not (-90 <= south < north <= 90 and -180 <= west < east <= 180):
            raise ValueError(f"Invalid bounding box for {unit_code}")
        bounding_boxes[unit_code] = (south, west, north, east)

    all_weather = []
    total = len(date_ranges) * len(WEATHER_VARIABLES)
    completed = 0

    # Each request retrieves the entire date range for one park and variable.
    for unit_code, (first_date, last_date) in date_ranges.items():
        start_date = first_date.strftime("%Y-%m-%d")
        end_date = last_date.strftime("%Y-%m-%d")
        bounding_box = bounding_boxes[unit_code]
        park_weather = None

        # A changed bounding box, date range, or endpoint gets a new cache key.
        cache_key = sha256(repr((BASE_URL, bounding_box, start_date, end_date)).encode()).hexdigest()[:12]

        for variable in WEATHER_VARIABLES:
            completed += 1
            cache_file = CACHE_DIR / f"{unit_code}_{variable}_{cache_key}.parquet"
            label = f"[{completed}/{total}] {unit_code} {variable}"
            try:
                if cache_file.exists():
                    print(f"{label}: loading cached weather", flush=True)
                    weather = pd.read_parquet(cache_file)
                else:
                    print(f"{label}: requesting {start_date} to {end_date}", flush=True)
                    weather = get_weather_data(unit_code, bounding_box, start_date, end_date, variable)

                validate_weather(weather, unit_code, bounding_box, start_date, end_date, [variable])
                if not cache_file.exists():
                    save_parquet(weather, cache_file)

                # Match variables by park, date, and grid coordinates, not row order.
                # An outer join detects any variable whose spatial grid differs.
                if park_weather is None:
                    park_weather = weather
                else:
                    merged = park_weather.merge(
                        weather, on=KEY_COLUMNS, how="outer",
                        validate="one_to_one", indicator=True,
                    )
                    if not merged["_merge"].eq("both").all():
                        raise ValueError(f"{label}: grid or dates differ across variables")
                    park_weather = merged.drop(columns="_merge")

            except Exception:
                print(f"Stopped at {unit_code} {variable}. Previously saved "
                      "park-variable caches will be reused on the next run.", flush=True)
                raise

        validate_weather(park_weather, unit_code, bounding_box, start_date, end_date, WEATHER_VARIABLES)
        all_weather.append(park_weather)

    # Keep raw monthly grid-cell data; park-level spatial aggregation happens later.
    monthly_weather = pd.concat(all_weather, ignore_index=True)
    if monthly_weather.duplicated(subset=KEY_COLUMNS).any():
        raise ValueError("Duplicate records in the combined weather dataset")
    monthly_weather = monthly_weather[KEY_COLUMNS + WEATHER_VARIABLES]
    monthly_weather = monthly_weather.sort_values(KEY_COLUMNS).reset_index(drop=True)
    save_parquet(monthly_weather, OUTPUT_FILE)

    print(f"\nSaved {OUTPUT_FILE}")
    print(f"Shape: {monthly_weather.shape}")
    print(monthly_weather.groupby("unit_code")["date"].agg(["min", "max", "nunique", "count"]))
    print(f"Missing values: {monthly_weather.isna().sum().sum()}")
    print(f"Elapsed time: {perf_counter() - started:.2f} seconds")
    return monthly_weather

if __name__ == "__main__":
    acquire_weather()