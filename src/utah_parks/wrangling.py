def clean_data(df):
    """
    Prepare national parks data for exploratory analysis.

    Parameters
    ----------
    df : pandas.DataFrame
        Merged national parks visitation and weather dataset.

    Returns
    -------
    pandas.DataFrame
        Dataset containing selected analysis variables,
        standardized park names, and categorical months.
    """
    keep = [
        "year",
        "month",
        "park_name",
        "backcountry_overnight_stays",
        "recreation_visits",
        "recreation_visitor_hours",
        "avg_daily_high_temp_f",
        "avg_daily_low_temp_f",
        "total_precipitation_in",
        "avg_wind_speed_mph",
        "snow_water_equivalent_in",
        "soil_moisture_in",
        "estimated_relative_humidity_pct",
        "total_overnight_stays",
        "total_visits_recreation_plus_non_recreation",
    ]

    df = df[keep].copy()

    df = df.rename(
        columns={
            "total_visits_recreation_plus_non_recreation": "total_visits"
        }
    )

    df["month"] = df["month"].astype("category")

    df["park_name"] = (
        df["park_name"]
        .astype("string")
        .str.replace("\u00a0", " ", regex=False)
        .str.replace(r"[\s.]+$", "", regex=True)
        .str.strip()
    )

    return df


def stay_rates(df):
    """
    Normalize visitation and overnight stay counts into proportions.

    Parameters
    ----------
    df : pandas.DataFrame
        Cleaned national parks dataset containing total_overnight_stays
        and total_visits.

    Returns
    -------
    pandas.DataFrame
        Dataset with visitation and overnight stay counts converted
        to proportions. Total columns remain unchanged.
        Zero denominators produce missing values.
    """
    df = df.copy()

    key_cols = ["total_overnight_stays", "total_visits"]

    for col_name, col_data in df.items():
        if col_name in key_cols:
            continue

        if "stays" in col_name:
            denominator = df["total_overnight_stays"]
            df[col_name] = col_data / denominator.where(denominator != 0)

        elif "visits" in col_name:
            denominator = df["total_visits"]
            df[col_name] = col_data / denominator.where(denominator != 0)

    return df


def count_rates(df):
    """
    Normalize monthly recreational visitation within each park.

    Parameters
    ----------
    df : pandas.DataFrame
        Dataset containing year, month, park_name, and
        recreation_visits as raw visitation counts.

    Returns
    -------
    pandas.DataFrame
        Wide-format dataset indexed by year and month, with
        each park's monthly visitation expressed per 1,000
        total recreational visits in the supplied dataset.
        Parks with zero total visits produce missing values.
    """
    wide = df.pivot_table(
        index=["year", "month"],
        columns="park_name",
        values="recreation_visits",
        aggfunc="sum",
        observed=True,
    )

    totals = wide.sum()

    return wide.div(totals.where(totals != 0)) * 1000


def filter_data(df, parks=None, start_year=None, end_year=None, months=None):
    """
    Filter national parks data by park, year, and month.

    Parameters
    ----------
    df : pandas.DataFrame
        National parks dataset.
    parks : str or list of str, optional
        Park names to include. Case-insensitive.
    start_year : int, optional
        Earliest year to include.
    end_year : int, optional
        Latest year to include.
    months : int or list of int, optional
        Calendar months to include (1-12).

    Returns
    -------
    pandas.DataFrame
        Filtered dataset with all original columns preserved.
    """
    df = df.copy()

    if parks is not None:
        if isinstance(parks, str):
            parks = [parks]

        parks = [park.strip().upper() for park in parks]

        park_names = (
            df["park_name"]
            .astype("string")
            .str.replace("\u00a0", " ", regex=False)
            .str.replace(r"[\s.]+$", "", regex=True)
            .str.strip()
            .str.upper()
        )

        df = df[park_names.isin(parks)]

    if start_year is not None:
        df = df[df["year"] >= start_year]

    if end_year is not None:
        df = df[df["year"] <= end_year]

    if months is not None:
        if isinstance(months, int):
            months = [months]

        df = df[df["month"].isin(months)]

    return df