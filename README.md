## NPS Data Acquisition and Processing

If you have already cloned the repository, run `git pull` to get the latest changes. You can also delete the two large CSV files previously downloaded to your computer, as they are no longer needed.

Run the following commands from the project root:

```bash
git pull
uv sync
uv run python scripts/acquire_nps.py
uv run python scripts/process_data.py
```

### Data Acquisition

`acquire_nps.py` downloads the official NPS visitation data, metadata, and park unit information into `data/raw/`. The tabular datasets are stored as compressed Parquet files. If the files already exist, the script skips downloading them again.

### Data Processing

`process_data.py` filters the visitation data to Utah's five national parks, performs data validation checks, and saves two cleaned datasets in `data/processed/`:

- **`utah_visitation_monthly.parquet`** — One observation per park, year, and month (2,820 observations).
- **`utah_visitation_yearly.parquet`** — One observation per park and year (235 observations).

Both datasets cover 1979–2025, include full park names and descriptive statistic names, and follow the `snake_case` column naming convention.

These datasets are ready to be merged with our additional data sources.

# variables of interest from processed data set

-recreation
-non-recreation(make standardized rates for each using total visits(maybe))
-non-recreation visits
-backcountry_overnight_stays
-nps_operated_campground_rv_overnight_stays
-nps_operated_campground_tent_overnight_stays