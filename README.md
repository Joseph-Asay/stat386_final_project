# Utah National Parks: Weather and Visitation

An end-to-end data science project exploring how weather conditions relate to recreational visitation across Utah's five national parks: Arches, Bryce Canyon, Canyonlands, Capitol Reef, and Zion.

**[Project Website](https://joseph-asay.github.io/stat386_final_project/)** · **[Interactive Dashboard](https://utah-parks-weather.streamlit.app/)** · **[Data Documentation](DATA_DOCUMENTATION.md)**

## Project Overview

We combine historical National Park Service visitation statistics with gridded TerraClimate weather data to investigate seasonal visitation patterns, differences between parks, and associations between weather and attendance. The project includes a reproducible data pipeline, an installable Python package, a technical report, and an interactive Streamlit dashboard.

| Dataset | Coverage |
|---|---:|
| National parks | 5 |
| Study period | 1979–2025 |
| Monthly park observations | 2,820 |
| Variables | 37 |

Exploratory analysis shows positive correlations between temperature and visitation across all five parks. These associations do not establish causation, particularly given shared seasonality and long-term visitation trends.

**Data:** [CSV](data/processed/utah_parks_monthly.csv) · [Parquet](data/processed/utah_parks_monthly.parquet)

## Quick Start

Requires Python 3.13 or newer and [uv](https://docs.astral.sh/uv/). Clone this repository, open a terminal in its root directory, and install the project:

```bash
uv sync
```

Run Python code using `uv run python` or the project's virtual environment:

```python
from utah_parks import load_data, clean_data, filter_data, plot_trends

df = clean_data(load_data("data/processed/utah_parks_monthly.parquet"))
recent = filter_data(df, parks=["Arches", "Zion"], start_year=2020)
plot_trends(recent, "recreation_visits").show()
```

The `utah_parks` package exposes nine reusable functions for data loading, wrangling, statistical summaries, correlations, and interactive visualization. Full API documentation and an executable tutorial are available on the project website.

## Interactive Dashboard

[Launch the Interactive Dashboard](https://utah-parks-weather.streamlit.app/)

Explore visitation trends, weather relationships, and summary statistics using park, year, and month filters.

To run the dashboard locally:

```bash
uv run streamlit run strmlit.py
```

## Reproducibility

Use the prepared dataset or rebuild it from the original sources:

```bash
uv run python scripts/run_all.py
```

Run the automated test suite:

```bash
uv run pytest -v
```

For source links, methodology, variable definitions, validation checks, and limitations, see the [data documentation](DATA_DOCUMENTATION.md).

## Technologies

Python · pandas · NumPy · xarray · statsmodels · Plotly · Streamlit · Quarto · uv · pytest

## Contributors

Coltran Ventura and Joey Asay · STAT 386, Brigham Young University
