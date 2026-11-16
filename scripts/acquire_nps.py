from pathlib import Path

import requests

import os

# -------------------------------------------------------
# NPS Visitor Use Statistics - Data Acquisition
#
# Downloads the official NPS historical visitation data
# and its accompanying metadata file.
#
# Both files are saved in data/raw/ and excluded from
# Git tracking through the project's .gitignore.
# -------------------------------------------------------

# Define the raw data directory relative to the project
# root, assuming this script is located in scripts/.
# This avoids depending on the current working directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

# Official NPS data sources.
# Main_Data.csv contains historical visitation statistics.
# metadata.xml provides documentation for the dataset.
sources = {
    "main_data.csv":
        "https://irma.nps.gov/DataStore/DownloadFile/756959?Reference=2317666",

    "metadata.xml":
        "https://irma.nps.gov/DataStore/DownloadFile/756961?Reference=2317666",
    
    "NPS_unit_list.xlsx":
        "https://www.nps.gov/aboutus/foia/upload/NPS-Unit-List.xlsx",

    "NPS_Price_pass_dat.json":
        "https://developer.nps.gov/api/v1/feespasses?q=price",
}

# Download each file and save it to the raw data folder.
for filename, url in sources.items():

    # Request the file from the NPS server.
    # The timeout prevents the request from hanging indefinitely.

    headers = {}

    if filename == "NPS_Price_pass_dat.json":
        headers["X-Api-Key"] = os.environ["NPS_API_KEY"]

    response = requests.get(url, headers=headers, timeout=120)

    # Raise an exception if the server returns an HTTP error.
    response.raise_for_status()

    # Check that the response is not an HTML error page
    # instead of the expected CSV or XML file.
    if b"<html" in response.content[:500].lower():
        raise ValueError(f"Unexpected HTML response for {filename}")

    # Save the downloaded file without modifying its contents.
    # Existing files with the same name will be overwritten.
    file_path = RAW_DIR / filename
    file_path.write_bytes(response.content)

    # Confirm that the file was saved successfully.
    print(f"Downloaded: {filename}")