import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px

st.header('Research question')

st.subheader("What Aspects of The Weather Contribute to National Park Attendance in Utah")

weather = pd.read_csv('data/processed/utah_parks_monthly.csv')

weather_cleaned = weather.rename(
    columns={"total_visits_recreation_plus_non_recreation": "total_visits"}
)

def stay_rates(df):
    df = df.copy()
    key_cols = ["total_overnight_stays", "total_visits"]
    key_words = ["stays", "visits"]

    for col_name, col_data in df.items():
        if col_name in key_cols:
            continue
        if key_words[0] in col_name:
            df[col_name] = col_data / df[key_cols[0]]
        elif key_words[1] in col_name:
            df[col_name] = col_data / df[key_cols[1]]

    return df

weather_cleaned = stay_rates(weather_cleaned)

keep = ['year', 'month', 'park_name','backcountry_overnight_stays', 
'recreation_visits', 'recreation_visitor_hours', 
'avg_daily_high_temp_f', 'avg_daily_low_temp_f', 
'total_precipitation_in', 'avg_wind_speed_mph', 
'snow_water_equivalent_in', 'soil_moisture_in', 
'estimated_relative_humidity_pct'
]

weather_cleaned = weather[keep]

weather_cleaned["month"] = weather_cleaned["month"].astype("category")

parks = sorted(weather_cleaned["park_name"].unique())
park = st.multiselect("Utah National Parks", parks, default=parks)

filtered_w = weather_cleaned[weather_cleaned["park_name"].isin(park)]

fig = px.strip(
    filtered_w,
    x="month",
    y="avg_daily_high_temp_f",
    color="park_name",
    stripmode="group",
    title="Average Daily High in F by Month"
)

fig = fig.update_xaxes(type="category")

weather_cols = [
    'avg_daily_high_temp_f', 'avg_daily_low_temp_f', 
    'total_precipitation_in', 'avg_wind_speed_mph', 
    'snow_water_equivalent_in', 'soil_moisture_in', 
    'estimated_relative_humidity_pct'
]

visitotime = px.strip(
    filtered_w,
    x = "month",
    y = 'recreation_visits',
    color = 'park_name',
    stripmode='group',
    title = 'monthly visitation totals'
)

col1, col2 = st.columns(2)

with col1:
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.plotly_chart(visitotime, use_container_width=True)

# Plot recreation_visits (y) against each weather metric's value (x) in a 3x3 grid
min_value = int(filtered_w['recreation_visits'].min())
max_value = int(filtered_w['recreation_visits'].max())

visits = st.slider("Visitation", min_value, max_value, (min_value, max_value))

filtered_w = filtered_w[filtered_w['recreation_visits'].between(visits[0], visits[1])]

weather_long = filtered_w.melt(
    id_vars=["recreation_visits", "park_name"],
    value_vars = weather_cols,
    var_name = "metric",
    value_name = "value", 
)

fig1s = sns.lmplot(
    data=weather_long,
    x="value",
    y="recreation_visits",
    hue="park_name",
    col="metric",
    col_wrap=3,
    sharex=False,
    ci=None,
    fit_reg=(len(park) == 1),
    legend = False,
    scatter_kws={"alpha": 0.5},
)

fig1s.set_titles("{col_name}")
fig1s.set_axis_labels("Weather Value", "Recreation Visits")
fig1s.figure.tight_layout()
st.pyplot(fig1s.figure)

months = sorted(weather_cleaned["month"].unique())
month_sel = st.selectbox("Month", months)

month_filtered = weather_cleaned[weather_cleaned["month"] == month_sel]

fig_visits, ax = plt.subplots(figsize=(10, 5))
sns.barplot(
    data=month_filtered,
    x="park_name",
    y="recreation_visits",
    estimator="sum",
    errorbar=None,
    ax=ax,
)
ax.tick_params(axis="x", rotation=45)
plt.setp(ax.get_xticklabels(), ha="right")
fig_visits.tight_layout()

st.pyplot(fig_visits)
plt.close(fig_visits)