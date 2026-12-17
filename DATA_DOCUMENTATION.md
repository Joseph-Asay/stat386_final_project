# Data Documentation

[Project README](README.md) · [Project website](https://joseph-asay.github.io/stat386_final_project/)

This document describes the sources, preparation, validation, variable definitions, and limitations of the Utah national parks visitation and weather dataset. It preserves the technical detail separately from the project landing page.

## Data Acquisition and Processing

From the project root, synchronize the environment and run the complete pipeline:

```bash
uv sync
uv run python scripts/run_all.py
```

The runner executes the six acquisition and processing scripts described below in dependency order, stops on errors, and exports the final merged data in both CSV and Parquet formats.

Previously downloaded data are cached locally to avoid unnecessary downloads. The initial weather acquisition may take considerably longer than subsequent runs.

### 1. NPS Data Acquisition

`acquire_nps.py` downloads the official NPS visitation data, metadata, and park unit information into `data/raw/`. Tabular datasets are stored as compressed Parquet files. Existing cached files are reused.

### 2. NPS Data Processing

`process_data.py` filters the visitation data to Utah's five national parks, performs data validation checks, and saves two cleaned datasets in `data/processed/`:

- **`utah_visitation_monthly.parquet`** — One observation per park, year, and month (2,820 observations).
- **`utah_visitation_yearly.parquet`** — One observation per park and year (235 observations).

Both datasets cover 1979–2025, include full park names and descriptive statistic names, and follow the `snake_case` column naming convention.

### 3. Geographic Coordinates

`add_coordinates.py` extracts the geographic bounding coordinates of each national park from the official NPS metadata.

For each park, we obtain:

- Northern and southern latitude boundaries.
- Eastern and western longitude boundaries.
- A representative midpoint calculated from the bounding coordinates.

The resulting dataset is saved as `data/processed/park_coordinates.parquet` and is used to determine the geographic area from which weather data are collected.

### 4. Weather Data Acquisition

`acquire_weather.py` retrieves historical monthly weather data from TerraClimate using its THREDDS data server.

Rather than collecting weather measurements from a single geographic point, we retrieve all available weather grid cells within each park's geographic bounding box. This provides a broader representation of the weather conditions surrounding each park.

We collect 14 original TerraClimate variables covering temperature, precipitation, wind, solar radiation, drought, and other environmental conditions.

Each park-variable combination is downloaded, validated, and cached independently. If the acquisition process is interrupted, previously downloaded data can be reused.

The combined raw weather dataset is saved as `data/raw/utah_weather_monthly.parquet`.

### 5. Weather Data Processing

`clean_weather.py` aggregates the raw grid-cell weather measurements into one observation per park, year, and month.

Each grid cell within a park's bounding box receives equal weight when calculating monthly spatial averages. Variables representing monthly totals, such as precipitation, are averaged across grid cells rather than summed because they represent water depths rather than total volumes.

Measurements are converted to more familiar units where applicable:

- Temperature: Celsius to Fahrenheit.
- Wind speed: meters per second to miles per hour.
- Water-depth measurements: millimeters to inches.

The processed weather dataset is saved as `data/processed/utah_weather_monthly.parquet`.

#### Original Weather Variables

| Variable | Description |
|---|---|
| `avg_daily_high_temp_f` | Monthly average daily maximum temperature (°F). |
| `avg_daily_low_temp_f` | Monthly average daily minimum temperature (°F). |
| `total_precipitation_in` | Monthly total precipitation (inches). |
| `avg_wind_speed_mph` | Monthly average wind speed (mph). |
| `avg_solar_radiation_w_m2` | Monthly average solar radiation (W/m²). |
| `snow_water_equivalent_in` | Water contained in the snowpack at the end of the month (inches). |
| `avg_vapor_pressure_kpa` | Monthly average actual vapor pressure (kPa). |
| `avg_vapor_pressure_deficit_kpa` | Monthly average difference between saturation and actual vapor pressure (kPa). |
| `palmer_drought_severity_index` | Index representing drought or unusually wet conditions. |
| `soil_moisture_in` | Soil moisture at the end of the month (inches). |
| `potential_evapotranspiration_in` | Potential monthly water loss through evaporation and transpiration (inches). |
| `actual_evapotranspiration_in` | Estimated actual monthly water loss through evaporation and transpiration (inches). |
| `climatic_water_deficit_in` | Difference between potential and actual evapotranspiration (inches). |
| `runoff_in` | Monthly estimated water runoff (inches). |

#### Engineered Weather Features

In addition to the original TerraClimate variables, we created four additional features to support our exploratory analysis.

**`estimated_mean_temp_f`**

An estimate of monthly mean temperature calculated by averaging the monthly average daily high and low temperatures.

$$
T_{mean} = \frac{T_{high} + T_{low}}{2}
$$

This provides a single temperature variable for investigating the relationship between temperature and visitation.

**`estimated_relative_humidity_pct`**

An approximation of relative humidity calculated using actual vapor pressure (VP) and vapor pressure deficit (VPD):

$$
RH = 100 \times \frac{VP}{VP + VPD}
$$

Relative humidity is estimated for each grid cell before calculating the park-level spatial average. This is an approximation based on monthly averages rather than a directly measured monthly average of relative humidity.

**`previous_month_mean_temp_f`**

The estimated mean temperature from the previous calendar month for the same park.

**`previous_month_precipitation_in`**

The total precipitation from the previous calendar month for the same park.

These two lagged features allow us to investigate whether weather conditions from the preceding month are associated with current visitation. For example, precipitation during one month may influence trail conditions and visitation during the following month.

Lagged values carry across calendar years but never across different parks. January 1979 has missing values for both lagged features because December 1978 falls outside our study period.

### 6. Merging the Datasets

`merge_data.py` combines the processed monthly visitation and weather datasets using three shared identifiers:

- `unit_code`
- `year`
- `month`

The script verifies that every park-month observation has exactly one matching record in both datasets and that no observations are lost or duplicated during the merge.

The final dataset is saved as:

- `data/processed/utah_parks_monthly.parquet`
- `data/processed/utah_parks_monthly.csv` (exported by `run_all.py`)

## Final Dataset

| Attribute | Value |
|---|---|
| Observations | 2,820 |
| Variables | 37 |
| National parks | 5 |
| Study period | January 1979 – December 2025 |
| Years covered | 47 |
| Observations per park | 564 |
| Unit of observation | One park per calendar month |
| Original weather variables | 14 |
| Engineered weather variables | 4 |
| Expected missing values | 10 |
| Expected duplicate observations | 0 |

The 10 expected missing values correspond to the two lagged weather features for the first month of each of the five parks. These values are intentionally left missing rather than imputed.

### Data Dictionary: Identifiers and Visitation Variables

All visitation measurements refer to the indicated park and calendar month. Visits and overnight stays are counts, and visitor hours are measured in hours.

| Variable | Data type | Description |
|---|---|---|
| `unit_code` | `str` | NPS park identifier (ARCH, BRCA, CANY, CARE, ZION). |
| `year` | `int64` | Calendar year (1979–2025). |
| `month` | `int64` | Calendar month (1–12). |
| `park_name` | `str` | National park name. |
| `backcountry_overnight_stays` | `int64` | Overnight stays in backcountry areas. |
| `concessionaire_operated_campground_overnight_stays` | `int64` | Overnight stays in concessionaire-operated campgrounds. |
| `concessionaire_operated_lodging_overnight_stays` | `int64` | Overnight stays in concessionaire-operated lodging. |
| `miscellaneous_overnight_stays` | `int64` | Overnight stays classified by NPS as miscellaneous. |
| `non_recreation_overnight_stays` | `int64` | Overnight stays classified as non-recreational. |
| `visitor_hours_recreation_plus_non_recreation` | `int64` | Combined recreational and non-recreational visitor hours. |
| `non_recreation_visits` | `int64` | Visits classified as non-recreational. |
| `non_recreation_visitor_hours` | `int64` | Non-recreational visitor hours. |
| `total_overnight_stays` | `int64` | Total overnight stays as reported by NPS. |
| `recreation_visits` | `int64` | Visits classified as recreational. |
| `recreation_visitor_hours` | `int64` | Recreational visitor hours. |
| `nps_operated_campground_rv_overnight_stays` | `int64` | RV overnight stays in NPS-operated campgrounds. |
| `nps_operated_campground_tent_overnight_stays` | `int64` | Tent overnight stays in NPS-operated campgrounds. |
| `nps_operated_campground_overnight_stays_tent_plus_rv` | `int64` | Combined tent and RV overnight stays in NPS-operated campgrounds. |
| `total_visits_recreation_plus_non_recreation` | `int64` | Combined recreational and non-recreational visits. |

The other 18 columns are documented under Original Weather Variables and Engineered Weather Features above. All 18 have data type `float64` in the prepared Parquet dataset. Together, these sections define all 37 variables. See the [official NPS metadata](https://irma.nps.gov/DataStore/Reference/Profile/2317666) for source-specific definitions.

### Loading the Dataset for Analysis

The final merged dataset should be the primary dataset used for exploratory data analysis.

```python
import pandas as pd

df = pd.read_parquet("data/processed/utah_parks_monthly.parquet")

print(df.shape)
print(df.head())
```

To inspect the available variables, data types, summary statistics, and missing values:

```python
print(df.columns.tolist())
print(df.info())
print(df.describe())
print(df.isna().sum())
```

There is no need to work directly with the raw visitation or weather datasets unless investigating the acquisition process or performing additional feature engineering.

## Generated Data Files

### Raw Data (`data/raw/`)

| File | Description |
|---|---|
| `main_data.parquet` | Original NPS visitation statistics. |
| `metadata.xml` | Official NPS metadata and variable definitions. |
| `NPS_unit_list.parquet` | Official NPS park unit information. |
| `utah_weather_monthly.parquet` | Combined monthly grid-cell weather observations. |
| `terraclimate_cache/` | Individually cached park-variable weather datasets. |

### Processed Data (`data/processed/`)

| File | Description |
|---|---|
| `utah_visitation_monthly.parquet` | Cleaned monthly visitation statistics. |
| `utah_visitation_yearly.parquet` | Cleaned yearly visitation statistics. |
| `park_coordinates.parquet` | Park bounding coordinates and geographic midpoints. |
| `utah_weather_monthly.parquet` | Aggregated monthly weather data, including engineered features. |
| `utah_parks_monthly.parquet` | Final merged dataset for exploratory analysis. |
| `utah_parks_monthly.csv` | CSV export of the final merged dataset. |

## Data Validation

Throughout the acquisition and processing pipeline, validation checks are used to ensure:

- All five national parks are represented.
- All 564 months are present for each park.
- No duplicate park-month observations exist.
- Weather grid cells have complete temporal coverage.
- Weather grid cells fall within their requested geographic bounding boxes.
- All weather variables share consistent geographic and temporal coverage.
- Weather and visitation records match one-to-one.
- No observations are lost or duplicated during the merge.
- Weather measurements contain valid, finite values.
- Engineered humidity estimates fall between 0% and 100%.
- Missing lagged weather values occur only in January 1979.

The scripts are designed to raise errors when unexpected data quality issues are encountered rather than silently dropping or modifying problematic observations.

## Important Data Limitations

Several limitations should be considered when conducting exploratory analysis and interpreting results:

- **Geographic coverage:** Weather measurements represent geographic bounding boxes rather than exact national park boundaries. Some weather grid cells may fall outside the actual park.
- **Spatial aggregation:** All weather grid cells receive equal weight, regardless of whether certain areas of a park receive more visitors than others.
- **Temporal aggregation:** Monthly averages may obscure extreme daily weather events that influence visitation.
- **Estimated features:** Estimated mean temperature and relative humidity are approximations rather than directly measured variables.
- **Seasonality:** Both weather and visitation exhibit seasonal patterns. An observed relationship between the two may partially reflect their shared seasonality.
- **Long-term trends:** Visitation is likely influenced by population growth, tourism trends, infrastructure development, park policies, and other factors beyond weather.
- **Correlation between variables:** Several weather variables are mathematically or physically related and may exhibit strong correlations.
- **Causality:** Relationships between weather and visitation should not automatically be interpreted as causal.
- **Generalizability:** Findings from Utah's five national parks may not necessarily generalize to national parks in other geographic regions.

### Entrance Fee Data

We also explored incorporating historical national park entrance fees into our dataset to investigate whether changes in admission prices are associated with recreational visitation.

However, the available historical pricing data were estimated to be only approximately 60% complete relative to our study period. Additionally, the data contain inconsistencies, gaps in historical coverage, and irregular pricing records across parks, particularly for Capitol Reef National Park.

Resolving these issues would require substantial additional research, data validation, and potentially unsupported assumptions about historical entrance fees. We determined that this effort was beyond the scope of our current project.

As a result, entrance fee data were excluded from the final dataset. Admission prices remain a potential explanatory variable that could be incorporated into future research. Their exclusion should be considered when interpreting long-term visitation trends and relationships between weather and visitation.

## Data Sources

**Collection period:** Early December 2026 (approximate, based on the project development timeline). Exact original access dates for individual source files were not recorded in the available documentation. The prepared dataset covers January 1979 through December 2025.

### National Park Service (NPS)

The National Park Service provides historical visitor use statistics, park unit information, and geographic metadata.

- [NPS Visitor Use Statistics](https://irma.nps.gov/Stats/)
- [NPS Visitation Dataset and Metadata](https://irma.nps.gov/DataStore/Reference/Profile/2317666)
- [NPS Park Unit List](https://www.nps.gov/aboutus/foia/upload/NPS-Unit-List.xlsx)

### TerraClimate

TerraClimate provides historical gridded monthly climate and climatic water balance data. We use its THREDDS data server to retrieve weather observations within the geographic bounding boxes of Utah's five national parks.

- [TerraClimate](https://www.climatologylab.org/terraclimate.html)

All data used in this project are publicly available and do not contain personally identifiable visitor information.
