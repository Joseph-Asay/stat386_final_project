def stay_rates(df):
    df = df.copy()
    key_cols = ["total_overnight_stays", "total_visits"]
    key_words = ["stays", "visits"]

    for col_name, col_data in df.items():
        if col_name in key_cols:
            continue
        if key_words[0] in col_name:
            df[col_name] = col_data / df[key_cols[0]]
        elif key_words[1] in col_name:
            df[col_name] = col_data / df[key_cols[1]]

    return df

def count_rates(df):
    df = df.copy()
    wide = df.pivot_table(
        index=["year", "month"],
        columns="park_name",
        values="recreation_visits",
        aggfunc="sum",
    )
    return wide / wide.sum() * 1000