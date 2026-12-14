import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px

st.header('Research question')

st.subheader("What Aspects of The Weather Contribute to National Park Attendance in Utah")

weather = pd.read_csv('data/processed/utah_parks_monthly.csv')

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

