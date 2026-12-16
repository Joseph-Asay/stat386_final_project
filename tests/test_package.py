import pandas as pd
import pytest

from utah_parks import (
    load_data,
    filter_data,
    stay_rates,
    count_rates,
    summarize_data,
    weather_correlations,
    plot_trends,
    plot_weather_relationship,
    clean_data
)


@pytest.fixture
def sample_data():
    return pd.DataFrame({
        "park_name": ["ARCHES", "ARCHES", "ZION", "ZION"],
        "year": [2020, 2020, 2020, 2020],
        "month": [1, 2, 1, 2],
        "recreation_visits": [100, 300, 200, 600],
        "total_visits": [200, 600, 400, 1200],
        "total_overnight_stays": [20, 40, 60, 80],
        "backcountry_overnight_stays": [5, 10, 15, 20],
        "avg_daily_high_temp_f": [30, 40, 40, 50],
    })


def test_load_data(sample_data, tmp_path):
    path = tmp_path / "sample.csv"
    sample_data.to_csv(path, index=False)

    result = load_data(path)

    pd.testing.assert_frame_equal(result, sample_data)


def test_filter_data(sample_data):
    result = filter_data(sample_data, parks="Zion", months=1)

    assert len(result) == 1
    assert result["recreation_visits"].iloc[0] == 200


def test_stay_rates(sample_data):
    result = stay_rates(sample_data)

    assert result["recreation_visits"].iloc[0] == pytest.approx(0.5)
    assert result["backcountry_overnight_stays"].iloc[0] == pytest.approx(0.25)


def test_count_rates(sample_data):
    result = count_rates(sample_data)

    assert result.shape == (2, 2)
    assert result["ARCHES"].sum() == pytest.approx(1000)
    assert result["ZION"].sum() == pytest.approx(1000)
    assert result.loc[(2020, 1), "ARCHES"] == pytest.approx(250)


def test_summarize_data(sample_data):
    result = summarize_data(
        sample_data,
        variables="recreation_visits",
        group_by="park_name",
        stats="mean",
    )

    assert result.loc["ARCHES", ("recreation_visits", "mean")] == 200
    assert result.loc["ZION", ("recreation_visits", "mean")] == 400


def test_weather_correlations(sample_data):
    result = weather_correlations(
        sample_data, "avg_daily_high_temp_f"
    )

    assert result.shape == (2, 1)
    assert result.iloc[0, 0] == pytest.approx(1.0)


def test_plot_trends(sample_data):
    fig = plot_trends(sample_data, "recreation_visits")

    assert len(fig.data) == 2
    assert fig.data[0].type == "scatter"


def test_plot_weather_relationship(sample_data):
    fig = plot_weather_relationship(
        sample_data, "avg_daily_high_temp_f"
    )

    assert len(fig.data) == 2
    assert fig.data[0].mode == "markers"

def test_clean_data(sample_data):
    df = sample_data.rename(columns={
        "total_visits": "total_visits_recreation_plus_non_recreation"
    })

    df["park_name"] = [" ARCHES. ", "ARCHES", "ZION", "ZION"]

    additional_columns = [
        "recreation_visitor_hours",
        "avg_daily_low_temp_f",
        "total_precipitation_in",
        "avg_wind_speed_mph",
        "snow_water_equivalent_in",
        "soil_moisture_in",
        "estimated_relative_humidity_pct",
    ]

    for col in additional_columns:
        df[col] = 1

    result = clean_data(df)

    assert result.shape == (4, 15)
    assert "total_visits" in result.columns
    assert result["park_name"].iloc[0] == "ARCHES"
    assert str(result["month"].dtype) == "category"
    assert df["park_name"].iloc[0] == " ARCHES. "


def test_load_parquet(sample_data, tmp_path):
    path = tmp_path / "sample.parquet"
    sample_data.to_parquet(path, index=False)

    pd.testing.assert_frame_equal(load_data(path), sample_data)


def test_invalid_file_format():
    with pytest.raises(ValueError):
        load_data("sample.txt")


def test_stay_rates_zero_denominator(sample_data):
    sample_data.loc[0, "total_visits"] = 0
    sample_data.loc[0, "total_overnight_stays"] = 0

    result = stay_rates(sample_data)

    assert pd.isna(result["recreation_visits"].iloc[0])
    assert pd.isna(result["backcountry_overnight_stays"].iloc[0])


def test_filter_empty(sample_data):
    result = filter_data(sample_data, start_year=2030)

    assert result.empty
    assert result.columns.equals(sample_data.columns)