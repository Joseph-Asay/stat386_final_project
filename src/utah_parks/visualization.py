import pandas as pd
import plotly.express as px


def plot_trends(df, variable, title=None):
    """
    Plot monthly trends for a selected variable across parks.

    Parameters
    ----------
    df : pandas.DataFrame
        National parks dataset containing year, month, and park_name.
    variable : str
        Numeric variable to visualize.
    title : str, optional
        Custom plot title.

    Returns
    -------
    plotly.graph_objects.Figure
        Interactive line plot with one line per park.
    """
    df = df.copy()

    df["date"] = pd.to_datetime({
        "year": df["year"],
        "month": df["month"].astype(int),
        "day": 1,
    })

    df = df.sort_values(["park_name", "date"])

    label = variable.replace("_", " ").title()

    fig = px.line(
        df,
        x="date",
        y=variable,
        color="park_name",
        title=title or f"{label} Over Time",
        labels={
            "date": "Date",
            variable: label,
            "park_name": "National Park",
        },
        template="plotly_white",
    )

    return fig


def plot_weather_relationship(
    df, weather_variable, target="recreation_visits", title=None
):
    """
    Visualize the relationship between weather and visitation.

    Parameters
    ----------
    df : pandas.DataFrame
        National parks visitation and weather dataset.
    weather_variable : str
        Weather variable to display on the x-axis.
    target : str, optional
        Variable to display on the y-axis.
        Defaults to recreation_visits.
    title : str, optional
        Custom plot title.

    Returns
    -------
    plotly.graph_objects.Figure
        Interactive scatterplot colored by national park.
    """
    weather_label = weather_variable.replace("_", " ").title()
    target_label = target.replace("_", " ").title()

    fig = px.scatter(
        df,
        x=weather_variable,
        y=target,
        color="park_name",
        hover_data=["year", "month"],
        title=title or f"{target_label} vs. {weather_label}",
        labels={
            weather_variable: weather_label,
            target: target_label,
            "park_name": "National Park",
        },
        opacity=0.6,
        template="plotly_white",
    )

    return fig