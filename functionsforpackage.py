
#functions to add to the package.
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

def count_rates(df):
    df = df.copy()
    wide = df.pivot_table(
        index=["year", "month"],
        columns="park_name",
        values="recreation_visits",
        aggfunc="sum",
    )
    return wide / wide.sum() * 1000


#you can also maybe add these cleaning steps I used in the report/analyis 
keep = ['year', 'month', 'park_name','backcountry_overnight_stays', 'recreation_visits', 'recreation_visitor_hours', 'avg_daily_high_temp_f', 'avg_daily_low_temp_f', 'total_precipitation_in', 'avg_wind_speed_mph', 'snow_water_equivalent_in', 'soil_moisture_in', 'estimated_relative_humidity_pct', 'total_overnight_stays','total_visits_recreation_plus_non_recreation']


weather_cleaned = weather[keep]

weather_cleaned = weather_cleaned.rename(
    columns={"total_visits_recreation_plus_non_recreation": "total_visits"}
)


weather_cleaned["month"] = weather_cleaned["month"].astype("category")

weather_cleaned['park_name'] = (
    weather_cleaned['park_name']
    .astype(str)
    .str.replace("\u00a0", " ", regex=False)   # non-breaking space -> normal space
    .str.replace(r"[\s.]+$", "", regex=True)    # drop trailing spaces/dots
    .str.strip()                                # drop leading whitespace too
)

# can you add these dependencies? 

import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import statsmodels.formula.api as smf
import streamlit as st