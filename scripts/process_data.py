from pathlib import Path

import pandas as pd
import xml.etree.ElementTree as ET

# -------------------------------------------------------
# NPS Visitor Use Statistics - Data Cleaning
#
# Filters historical NPS visitation data to Utah's five
# national parks and creates separate monthly and yearly
# visitation datasets.
#
# Assertion checks ensure data completeness, uniqueness,
# and consistency throughout the cleaning process.
# -------------------------------------------------------

# Define the raw data directory relative to the project
# root, assuming this script is located in scripts/.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

# Load the cached NPS visitation and park unit datasets.
visitation = pd.read_parquet(RAW_DIR / "main_data.parquet")
units = pd.read_parquet(RAW_DIR / "NPS_unit_list.parquet")

# Define the unit codes for Utah's five national parks.
utah_units = ["ARCH", "BRCA", "CANY", "CARE", "ZION"]

# Filter the park unit dataset to Utah's national parks
# and remove unnecessary administrative columns.
filtered_units = (
    units[units["Park Code"].isin(utah_units)]
    .drop(columns=["Type", "Org Code", "Region"])
)

# Verify that each of the five national parks is present
# and has exactly one entry in the park unit dataset.
assert set(filtered_units["Park Code"]) == set(utah_units), \
    "One or more Utah national parks are missing."

assert filtered_units["Park Code"].is_unique, \
    "Duplicate park unit codes detected."

# Create a dictionary mapping each park code to its
# corresponding park information.
units_dict = filtered_units.set_index("Park Code").to_dict("index")

# Filter the historical visitation data to Utah's five
# national parks and sort chronologically within each park.
utah_visitation = (
    visitation[visitation["UnitCode"].isin(utah_units)]
    .sort_values(by=["UnitCode", "Year", "Month"])
)

# Verify that visitation data exists for all five parks.
assert set(utah_visitation["UnitCode"]) == set(utah_units), \
    "Visitation data is missing for one or more parks."

# Verify that each park, year, month, and statistic
# combination contains exactly one observation.
assert not utah_visitation.duplicated(
    subset=["UnitCode", "Year", "Month", "Statistic"]
).any(), "Duplicate visitation observations detected."

# Verify that all recorded months are valid.
assert utah_visitation["Month"].isin(range(1, 13)).all(), \
    "Invalid month values detected."

# Pivot the visitation data from long to wide format.
# Each row represents one park, year, and month, with
# each visitation statistic stored in its own column.
utah_visitation_monthly = (
    utah_visitation
    .pivot(
        index=["UnitCode", "Year", "Month"],
        columns="Statistic",
        values="Value"
    )
    .reset_index()
    .rename_axis(None, axis=1)
)

# Verify that the monthly dataset contains no missing values.
assert not utah_visitation_monthly.isna().any().any(), \
    "Missing values detected in the monthly dataset."

# Verify that every recorded park-year combination
# contains all 12 months.
assert (
    utah_visitation_monthly
    .groupby(["UnitCode", "Year"])["Month"]
    .nunique()
    .eq(12)
    .all()
), "Incomplete park-year combinations detected."

# Aggregate monthly visitation statistics into yearly
# totals. Each row represents one park and year.
utah_visitation_yearly = (
    utah_visitation_monthly
    .drop(columns="Month")
    .groupby(["UnitCode", "Year"], as_index=False)
    .sum(min_count=1)
)

# Verify that the yearly dataset contains no missing values.
assert not utah_visitation_yearly.isna().any().any(), \
    "Missing values detected in the yearly dataset."

# Verify that each park-year combination is unique.
assert not utah_visitation_yearly.duplicated(
    subset=["UnitCode", "Year"]
).any(), "Duplicate yearly observations detected."

# Verify that there are exactly 12 monthly observations
# for every yearly observation.
assert len(utah_visitation_monthly) == 12 * len(utah_visitation_yearly), \
    "Monthly and yearly observation counts are inconsistent."

# Confirm that all data validation checks passed.
print("All NPS visitation data validation checks passed.")


# Parse the NPS metadata XML file and retrieve the
# root element of the document.
tree = ET.parse(RAW_DIR / "metadata.xml")
root = tree.getroot()

# Locate the metadata for the main visitation dataset.
main_table = root.find(
    ".//dataTable[entityName='Main VUStats Dataset']"
)

# Locate the attribute containing the visitation
# statistic codes and their corresponding definitions.
statistic_attribute = main_table.find(
    "./attributeList/attribute[attributeName='Statistic']"
)

# Retrieve all statistic code definitions.
statistic_definitions = statistic_attribute.findall(
    ".//codeDefinition"
)

# Create a dictionary mapping each statistic abbreviation
# to its full name using the official NPS metadata.
statistics_dict = {
    statistic.findtext("code"): statistic.findtext("definition")
    for statistic in statistic_definitions
}

# Verify that every recorded statistic has a corresponding
# definition and that no definitions are missing.
assert set(utah_visitation["Statistic"]).issubset(
    statistics_dict.keys()
), "One or more statistic definitions are missing."

assert all(statistics_dict.values()), \
    "Empty statistic definitions detected."

# Replace the abbreviated statistic column names with
# their full names in both visitation datasets.
utah_visitation_monthly = utah_visitation_monthly.rename(
    columns=statistics_dict
)

utah_visitation_yearly = utah_visitation_yearly.rename(
    columns=statistics_dict
)

# Create a dictionary mapping each park unit code to
# its full park name using the existing units dictionary.
park_names_dict = {
    code: info["Name"]
    for code, info in units_dict.items()
}

# Add the full park names to both visitation datasets
# while preserving the original park unit codes.
utah_visitation_monthly.insert(
    1, "ParkName",
    utah_visitation_monthly["UnitCode"].map(park_names_dict)
)

utah_visitation_yearly.insert(
    1, "ParkName",
    utah_visitation_yearly["UnitCode"].map(park_names_dict)
)

# Verify that every park unit code was successfully
# mapped to its corresponding full park name.
assert utah_visitation_monthly["ParkName"].notna().all(), \
    "Missing park names in the monthly dataset."

assert utah_visitation_yearly["ParkName"].notna().all(), \
    "Missing park names in the yearly dataset."

# Standardize column names to lowercase snake_case
# and remove unnecessary punctuation.
for df in [utah_visitation_monthly, utah_visitation_yearly]:
    df.columns = (
        df.columns
        .str.replace(r"([a-z])([A-Z])", r"\1_\2", regex=True)
        .str.lower()
        .str.replace(r"[^a-z0-9]+", "_", regex=True)
        .str.strip("_")
    )

    # Verify that all standardized column names are unique.
    assert df.columns.is_unique, \
        "Duplicate column names detected after standardization."

# Define the processed data directory and create it
# if it does not already exist.
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# Save the cleaned monthly and yearly visitation
# datasets as Parquet files for subsequent analysis.
utah_visitation_monthly.to_parquet(
    PROCESSED_DIR / "utah_visitation_monthly.parquet",
    index=False
)

utah_visitation_yearly.to_parquet(
    PROCESSED_DIR / "utah_visitation_yearly.parquet",
    index=False
)

# Confirm that both processed datasets were saved.
print("Saved: utah_visitation_monthly.parquet")
print("Saved: utah_visitation_yearly.parquet")