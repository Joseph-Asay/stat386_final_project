from pathlib import Path
from io import BytesIO

import pandas as pd
import requests

# -------------------------------------------------------
# NPS Visitor Use Statistics - Data Acquisition
#
# Downloads and caches NPS data locally.
# Existing cached files are reused to avoid unnecessary
# downloads.
# -------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

RAW_DIR.mkdir(parents=True, exist_ok=True)

# Official NPS data sources
sources = {
    "main_data.parquet":
        "https://irma.nps.gov/DataStore/DownloadFile/756959?Reference=2317666",

    "metadata.xml":
        "https://irma.nps.gov/DataStore/DownloadFile/756961?Reference=2317666",

    "NPS_unit_list.parquet":
        "https://www.nps.gov/aboutus/foia/upload/NPS-Unit-List.xlsx",
}

for filename, url in sources.items():

    file_path = RAW_DIR / filename

    # Skip download if cached file already exists
    if file_path.exists():
        print(f"Using cached file: {filename}")
        continue

    # Download data
    response = requests.get(url, timeout=120)
    response.raise_for_status()

    # Check for unexpected HTML responses
    if b"<html" in response.content[:500].lower():
        raise ValueError(f"Unexpected HTML response for {filename}")

    # Convert tabular data to Parquet
    if filename == "main_data.parquet":
        df = pd.read_csv(BytesIO(response.content))
        df.to_parquet(file_path, index=False)

    elif filename == "NPS_unit_list.parquet":
        df = pd.read_excel(
            BytesIO(response.content),
            dtype={"Org Code": "string"}
        )
        df.to_parquet(file_path, index=False)

    else:
        file_path.write_bytes(response.content)

    print(f"Downloaded and cached: {filename}")