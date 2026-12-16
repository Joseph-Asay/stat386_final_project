from pathlib import Path
import calendar

import plotly.express as px
import streamlit as st

from utah_parks import (
    load_data,
    clean_data,
    count_rates,
    filter_data,
    summarize_data,
    weather_correlations,
    plot_trends,
    plot_weather_relationship,
)

st.set_page_config(
    page_title="Utah National Parks | Weather & Visitation",
    page_icon="🏞️",
    layout="wide",
)

DATA_DIR = Path(__file__).resolve().parent / "data" / "processed"
DATA_FILES = [
    DATA_DIR / "utah_parks_monthly.csv",
    DATA_DIR / "utah_parks_monthly.parquet",
]

WEATHER_LABELS = {
    "avg_daily_high_temp_f": "Average daily high temperature (°F)",
    "avg_daily_low_temp_f": "Average daily low temperature (°F)",
    "total_precipitation_in": "Total precipitation (in)",
    "avg_wind_speed_mph": "Average wind speed (mph)",
    "snow_water_equivalent_in": "Snow water equivalent (in)",
    "soil_moisture_in": "Soil moisture (in)",
    "estimated_relative_humidity_pct": "Estimated relative humidity (%)",
}

PARK_COLORS = {
    "ARCHES": "#BC5A36",
    "BRYCE CANYON": "#D79437",
    "CANYONLANDS": "#825A9A",
    "CAPITOL REEF": "#368577",
    "ZION": "#426CA9",
}

MONTH_NAMES = {i: calendar.month_abbr[i] for i in range(1, 13)}


@st.cache_data
def get_data(path, modified_time):
    """Load and clean a prepared dataset; refresh cache when the file changes."""
    return clean_data(load_data(path))


def style_park_chart(fig):
    """Keep park colors and legend names consistent across charts."""
    for trace in fig.data:
        if trace.name in PARK_COLORS:
            trace.update(marker_color=PARK_COLORS[trace.name])
            if trace.mode and "lines" in trace.mode:
                trace.update(line_color=PARK_COLORS[trace.name])
            trace.name = trace.name.title()
    fig.update_layout(legend_title_text="National park")
    return fig


st.title("Utah National Parks")
st.subheader("Weather & recreational visitation")
st.markdown(
    "**Research question:** How are weather conditions associated with "
    "recreational visitation at Utah's five national parks?"
)

data_path = next((path for path in DATA_FILES if path.is_file()), None)
if data_path is None:
    st.error(
        "The prepared dataset is missing. Place utah_parks_monthly.csv or "
        "utah_parks_monthly.parquet in data/processed/."
    )
    st.stop()

try:
    data = get_data(str(data_path), data_path.stat().st_mtime_ns)
except (OSError, ValueError, KeyError, ImportError) as exc:
    st.error(f"Unable to load the prepared dataset: {exc}")
    st.stop()

if data.empty:
    st.error("The prepared dataset contains no observations.")
    st.stop()

# Shared filters apply to every tab.
st.sidebar.header("Explore the data")

parks = sorted(data["park_name"].dropna().unique().tolist())
selected_parks = st.sidebar.multiselect(
    "National parks", parks, default=parks, format_func=str.title
)

first_year = int(data["year"].min())
last_year = int(data["year"].max())
if first_year == last_year:
    start_year = end_year = first_year
    st.sidebar.caption(f"Year: {first_year}")
else:
    start_year, end_year = st.sidebar.slider(
        "Year range",
        min_value=first_year,
        max_value=last_year,
        value=(first_year, last_year),
    )

selected_months = st.sidebar.multiselect(
    "Calendar months",
    options=list(MONTH_NAMES),
    default=list(MONTH_NAMES),
    format_func=MONTH_NAMES.get,
)

st.sidebar.divider()
st.sidebar.caption(
    "Sources: National Park Service Visitor Use Statistics and TerraClimate. "
    "Each record represents one park during one calendar month."
)

if not selected_parks or not selected_months:
    st.info("Select at least one park and one calendar month to begin.")
    st.stop()

filtered = filter_data(
    data,
    parks=selected_parks,
    start_year=start_year,
    end_year=end_year,
    months=selected_months,
)

if filtered.empty:
    st.info("No observations match these filters. Try a wider selection.")
    st.stop()

visits = filtered["recreation_visits"]
st.caption(
    f"Showing {filtered['park_name'].nunique()} parks · "
    f"{start_year}–{end_year} · {len(filtered):,} park-month observations"
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total recreational visits", f"{visits.sum():,.0f}")
k2.metric("Mean visits per park-month", f"{visits.mean():,.0f}")
k3.metric("Peak visits in one park-month", f"{visits.max():,.0f}")
k4.metric("Park-month observations", f"{len(filtered):,}")

overview, relationships, data_tab = st.tabs(
    ["Visitation trends", "Weather relationships", "Explore data"]
)

with overview:
    st.header("How does visitation change over time?")

    metric = st.radio(
        "Visitation measure",
        ["Raw recreational visits", "Normalized visitation"],
        horizontal=True,
    )

    if metric == "Normalized visitation":
        wide = count_rates(filtered)
        if not wide.notna().any().any():
            st.info("Normalization is undefined: the selected parks have zero total visits.")
        else:
            normalized = wide.reset_index().melt(
                id_vars=["year", "month"],
                var_name="park_name",
                value_name="visits_per_1000",
            )
            fig = plot_trends(
                normalized,
                "visits_per_1000",
                title="Relative visitation over time",
            )
            fig.update_yaxes(title_text="Visits per 1,000 selected park visits")
            st.plotly_chart(style_park_chart(fig), width="stretch")
            st.caption(
                "Each park with a positive visitation total is scaled to 1,000 "
                "across the currently selected observations. Changing the filters "
                "changes the denominator. This is not a share of all parks' visits."
            )
    else:
        fig = plot_trends(
            filtered,
            "recreation_visits",
            title="Monthly recreational visitation",
        )
        fig.update_yaxes(title_text="Recreational visits")
        st.plotly_chart(style_park_chart(fig), width="stretch")

    if len(selected_months) < 12:
        st.caption("Lines connect selected observations; omitted months are not displayed.")

    st.subheader("Seasonal visitation patterns")
    seasonal = summarize_data(
        filtered,
        variables="recreation_visits",
        group_by=["park_name", "month"],
        stats="mean",
    )
    seasonal.columns = ["mean_visits"]
    seasonal = seasonal.reset_index()
    seasonal["month"] = seasonal["month"].astype(int)
    seasonal = seasonal.sort_values(["park_name", "month"])

    seasonal_fig = px.line(
        seasonal,
        x="month",
        y="mean_visits",
        color="park_name",
        markers=True,
        color_discrete_map=PARK_COLORS,
        labels={"month": "Calendar month", "mean_visits": "Mean recreational visits"},
        template="plotly_white",
    )
    seasonal_fig.update_xaxes(
        tickmode="array", tickvals=list(MONTH_NAMES),
        ticktext=list(MONTH_NAMES.values()), range=[0.5, 12.5]
    )
    st.plotly_chart(style_park_chart(seasonal_fig), width="stretch")
    st.caption(
        "Each point is the mean recreational visitation for that park and "
        "calendar month across the selected years."
    )

with relationships:
    st.header("How is weather associated with visitation?")

    weather_variable = st.selectbox(
        "Weather variable",
        options=list(WEATHER_LABELS),
        format_func=WEATHER_LABELS.get,
    )

    scatter = plot_weather_relationship(
        filtered,
        weather_variable,
        title=f"Recreational visits vs. {WEATHER_LABELS[weather_variable]}",
    )
    scatter.update_xaxes(title_text=WEATHER_LABELS[weather_variable])
    scatter.update_yaxes(title_text="Recreational visits")
    st.plotly_chart(style_park_chart(scatter), width="stretch")
    st.caption("Each point represents one park-month. Hover to see its date and park.")

    st.subheader("Weather correlations by park")
    method = st.radio(
        "Correlation method",
        ["Pearson", "Spearman"],
        horizontal=True,
    )

    correlations = weather_correlations(
        filtered,
        weather_variables=list(WEATHER_LABELS),
        method=method.lower(),
    )
    correlations = correlations.rename(columns=WEATHER_LABELS)
    correlations.index = correlations.index.str.title()

    if correlations.notna().any().any():
        heatmap = px.imshow(
            correlations,
            zmin=-1,
            zmax=1,
            color_continuous_scale="RdBu",
            text_auto=".2f",
            aspect="auto",
            labels={"color": "Correlation", "x": "Weather variable", "y": "Park"},
            template="plotly_white",
        )
        heatmap.update_xaxes(tickangle=-35, side="bottom")
        heatmap.update_layout(height=420, margin=dict(b=150))
        st.plotly_chart(heatmap, width="stretch")
    else:
        st.info("Correlations are undefined for the current selection.")

    st.caption(
        "Pearson measures linear association; Spearman measures rank-based "
        "monotonic association. Missing coefficients indicate insufficient "
        "paired observations or a constant variable."
    )
    st.warning(
        "Weather and visitation both vary seasonally. These correlations do not "
        "adjust for seasonality, long-term visitation trends, park closures, or "
        "other confounding factors and should not be interpreted as causal effects."
    )

with data_tab:
    st.header("Inspect and download the selected data")

    variable_options = ["recreation_visits", "total_overnight_stays", *WEATHER_LABELS]
    variable_labels = {
        "recreation_visits": "Recreational visits",
        "total_overnight_stays": "Total overnight stays",
        **WEATHER_LABELS,
    }
    summary_variable = st.selectbox(
        "Variable to summarize", variable_options, format_func=variable_labels.get
    )
    summary = summarize_data(
        filtered,
        variables=summary_variable,
        group_by="park_name",
    )
    summary.columns = summary.columns.get_level_values(-1)
    summary.index = summary.index.str.title()

    st.subheader("Summary statistics by park")
    st.dataframe(summary.round(2), width="stretch")

    st.subheader("Filtered monthly observations")
    st.dataframe(filtered, width="stretch", hide_index=True)
    st.download_button(
        label="Download filtered data (CSV)",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="utah_parks_filtered.csv",
        mime="text/csv",
    )

st.divider()
st.caption(
    f"Dataset: {first_year}–{last_year} · National Park Service and TerraClimate. "
    "Weather measurements are monthly spatial averages across park bounding boxes. "
    "Visitation counts represent visits, not unique people."
)
