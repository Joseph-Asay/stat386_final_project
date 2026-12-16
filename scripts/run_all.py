from pathlib import Path
import subprocess
import sys

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT_DIR / "scripts"


def main():
    """Execute the complete data acquisition and preparation pipeline."""

    scripts = [
        "acquire_nps.py",
        "process_data.py",
        "add_coordinates.py",
        "acquire_weather.py",
        "clean_weather.py",
        "merge_data.py",
    ]

    for script in scripts:
        print(f"\nRunning {script}...", flush=True)

        subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / script)],
            cwd=ROOT_DIR,
            check=True,
        )

    # Export the prepared dataset as CSV.
    data_dir = ROOT_DIR / "data" / "processed"

    df = pd.read_parquet(data_dir / "utah_parks_monthly.parquet")
    df.to_csv(data_dir / "utah_parks_monthly.csv", index=False)

    print("\nData pipeline completed successfully!")
    print(f"Final dataset shape: {df.shape}")


if __name__ == "__main__":
    main()