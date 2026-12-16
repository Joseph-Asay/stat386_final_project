import pandas as pd

def summarize_data(df, variables, group_by=None, stats=None):
    """
    Calculate summary statistics for selected variables.

    Parameters
    ----------
    df : pandas.DataFrame
        National parks dataset.
    variables : str or list of str
        Numeric variables to summarize.
    group_by : str or list of str, optional
        Columns to group observations by.
        If None, summarize the entire dataset.
    stats : str or list of str, optional
        Summary statistics to calculate.
        Defaults to count, mean, std, min, median, and max.

    Returns
    -------
    pandas.DataFrame
        Summary statistics for the selected variables and groups.
        Missing values are excluded from the default statistics.
    """
    if isinstance(variables, str):
        variables = [variables]

    if stats is None:
        stats = ["count", "mean", "std", "min", "median", "max"]

    if isinstance(stats, str):
        stats = [stats]

    if group_by is None:
        return df[variables].agg(stats).T

    return df.groupby(group_by, observed=True)[variables].agg(stats)


def weather_correlations(
    df, weather_variables, target="recreation_visits", method="pearson"
):
    """
    Calculate correlations between weather and visitation by park.

    Parameters
    ----------
    df : pandas.DataFrame
        National parks visitation and weather dataset.
    weather_variables : str or list of str
        Weather variables to correlate with the target.
    target : str, optional
        Target variable. Defaults to recreation_visits.
    method : str, optional
        Correlation method: pearson, spearman, or kendall.
        Defaults to pearson.

    Returns
    -------
    pandas.DataFrame
        Correlation coefficients with parks as rows and weather
        variables as columns. Missing values are excluded pairwise.
    """
    if isinstance(weather_variables, str):
        weather_variables = [weather_variables]

    results = {}

    for park, group in df.groupby("park_name", observed=True):
        results[park] = group[weather_variables].corrwith(
            group[target], method=method
        )

    return pd.DataFrame.from_dict(results, orient="index").rename_axis(
        "park_name"
    )