from pathlib import Path

import pandas as pd
import xml.etree.ElementTree as ET

# -------------------------------------------------------
# NPS Visitor Use Statistics - Geographic Coordinates
#
# Extracts geographic bounding coordinates from the
# official NPS metadata and calculates a representative
# midpoint for each of Utah's five national parks.
#
# The coordinates are saved as a Parquet file for
# subsequent weather acquisition and geographic analysis.
# -------------------------------------------------------

# Define the raw and processed data directories relative
# to the project root, assuming this script is located
# in scripts/.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = PROJECT_ROOT / "data" / "processed"
RAW_DIR = PROJECT_ROOT / "data" / "raw"

# Create the processed data directory if it does not
# already exist.
PROC_DIR.mkdir(parents=True, exist_ok=True)

# Parse the NPS metadata XML file and retrieve the
# root element of the document.
tree = ET.parse(RAW_DIR / "metadata.xml")
root = tree.getroot()

# Retrieve the geographic coverage elements containing
# the bounding coordinates for each NPS park unit.
geographic_coverage = root.findall(".//geographicCoverage")

# Initialize a dictionary to store the calculated
# geographic midpoint for each park.
park_coordinates = {}

for park in geographic_coverage:

    # Extract the park unit code from its geographic
    # description.
    description = park.findtext("geographicDescription")
    code = description.split(":")[-1].strip()

    # Only retain Utah's five national parks.
    if code not in ["ARCH", "BRCA", "CANY", "CARE", "ZION"]:
        continue

    # Retrieve the geographic bounding coordinates
    # for the current park.
    bounds = park.find("boundingCoordinates")

    north = float(bounds.findtext("northBoundingCoordinate"))
    south = float(bounds.findtext("southBoundingCoordinate"))
    east = float(bounds.findtext("eastBoundingCoordinate"))
    west = float(bounds.findtext("westBoundingCoordinate"))

    # Verify that the bounding coordinates are valid
    # and geographically consistent.
    assert -90 <= south <= north <= 90, \
        f"Invalid latitude boundaries for {code}."

    assert -180 <= west <= east <= 180, \
        f"Invalid longitude boundaries for {code}."

    # Verify that the park has not already been recorded.
    assert code not in park_coordinates, \
        f"Duplicate geographic coordinates detected for {code}."

    # Calculate the midpoint of the park's bounding box
    # and store its latitude and longitude.
    park_coordinates[code] = {
        "latitude": (north + south) / 2,
        "longitude": (east + west) / 2,
        "lat_north": north,
        "lat_south": south,
        "lon_east": east,
        "lon_west": west
    }

# Verify that coordinates exist for all five parks.
assert set(park_coordinates) == set(["ARCH", "BRCA", "CANY", "CARE", "ZION"]), \
    "Coordinates are missing for one or more parks."

# Convert the nested coordinates dictionary into a
# DataFrame, using the park unit codes as row indices.
coordinates = pd.DataFrame.from_dict(park_coordinates, orient="index")

# Convert the row index into a unit_code column to
# allow merging with other datasets.
coordinates = coordinates.rename_axis("unit_code").reset_index()

# Verify that each park has exactly one coordinate pair
# and that no coordinate values are missing.
assert coordinates["unit_code"].is_unique, \
    "Duplicate park unit codes detected."

assert not coordinates.isna().any().any(), \
    "Missing values detected in the coordinates dataset."

# Confirm that all coordinate validation checks passed.
print("All park coordinate validation checks passed.")

# Save the park coordinates as a Parquet file for
# subsequent data acquisition and analysis.
coordinates.to_parquet(
    PROC_DIR / "park_coordinates.parquet",
    index=False
)

# Confirm that the processed dataset was saved.
print("Saved: park_coordinates.parquet")