from pathlib import Path

import pandas as pd

def load_data(path):
    """
    Load a prepared national parks dataset.

    Parameters
    ----------
    path : str or pathlib.Path
        Path to a CSV or Parquet dataset.

    Returns
    -------
    pandas.DataFrame
        The requested national parks dataset.

    Raises
    ------
    ValueError
        If the file format is not supported.
    """
    path = Path(path)

    if path.suffix.lower() == ".parquet":
        return pd.read_parquet(path)

    elif path.suffix.lower() == ".csv":
        return pd.read_csv(path)

    else:
        raise ValueError("File must be a CSV or Parquet file.")