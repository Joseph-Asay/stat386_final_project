import streamlit as st
import pandas as pd

final_data = pd.read_parquet("data/processed/utah_parks_monthly.parquet")


st.dataframe(final_data)