# Helper functions for data parsing and processing.
# Parses the uploaded file from dcc.Upload.

import base64
import io
import os
import json

import pandas as pd

# Return absolute path to a file in 'data/' directory.
def get_data_path(filename):

    data_dir = os.path.join(os.path.dirname(__file__), "data")
    return os.path.join(data_dir, filename)

# Parse the 'contents' payload coming from 'dcc.Upload' when a user uploads a file.
def parse_contents(contents, filename=None):
    
    if isinstance(contents, list):
        if len(contents) == 0:
            raise ValueError("No contents provided")
        contents = contents[0]

    if isinstance(filename, list):
        filename = filename[0] if filename else None

    if not contents:
        raise ValueError("No contents provided")

    content_type, content_string = contents.split(",", 1)
    decoded = base64.b64decode(content_string)
    try:
        return pd.read_csv(io.StringIO(decoded.decode("utf-8")))
    except Exception:
        raise

# Load category mapping JSON from specified path or default location.
def load_cat_map(path_or_none=None):

    if path_or_none is None:
        cat_map_path = get_data_path("cat_map.json")
    else:
        cat_map_path = path_or_none
    try:
        with open(cat_map_path, "r") as f:
            return json.load(f)
    except Exception:
        return {}

# Loads passed CardData.csv as a pandas DataFrame or from default location.
def load_carddata(path_or_df=None):

    if path_or_df is None:
        path_or_df = get_data_path("CardData.csv")
    if isinstance(path_or_df, (str, bytes)):
        df = pd.read_csv(path_or_df)
    else:
        df = path_or_df.copy()
    df.columns = [c.strip() for c in df.columns]
    return df

# Loads passed delaware_sample.csv as a pandas DataFrame or from default location.
def load_delaware(path_or_df=None, dtype=None):

    if path_or_df is None:
        path_or_df = get_data_path("delaware_sample.csv")
    if isinstance(path_or_df, (str, bytes)):
        return pd.read_csv(path_or_df, dtype=dtype)
    else:
        return path_or_df.copy()

# Load one of the sample transaction CSVs from the data folder. This fucntion is used to provide users with sample data for trying out the app
def load_sample_txns(name="sample_txns_1.csv"):

    return pd.read_csv(get_data_path(name), dtype=str)


# Prepare data for charts on explorer page.
def prepare_bundle(df):
   
    df = df.copy()
    
    df["TRANS_DT"] = pd.to_datetime(df["TRANS_DT"])
    df["MERCHANDISE_AMT"] = pd.to_numeric(df["MERCHANDISE_AMT"], errors="coerce")
    df["FISCAL_YEAR"] = pd.to_numeric(df["FISCAL_YEAR"], errors="coerce")
    df["FISCAL_PERIOD"] = pd.to_numeric(df["FISCAL_PERIOD"], errors="coerce")

    df = df.dropna(subset=["TRANS_DT", "MERCHANDISE_AMT"])
    
    # Rename columns to be used in aggregation logic and on the explorer page
    base = df.rename(columns={
        "TRANS_DT": "date",
        "MERCHANDISE_AMT": "amount",
        "DIV_NAME": "div",
        "CAT_DESCR": "cat_descr",
        "FISCAL_YEAR": "year"
    })
    
    # Map FISCAL_PERIOD (1-12) to quarters Q1-Q4
    base["quarter"] = pd.cut(df["FISCAL_PERIOD"], bins=[0, 3, 6, 9, 12], labels=["Q1", "Q2", "Q3", "Q4"], include_lowest=True)
    
    # Apply category mapping
    cat_map = load_cat_map()
    base["MODEL_CAT"] = base["cat_descr"].map(cat_map).fillna("all_other")
    
    # Aggregations
    by_year = base.groupby("year", as_index=False)["amount"].sum()
    by_quarter = base.groupby(["year", "quarter"], as_index=False)["amount"].sum()
    by_div = base.groupby(["year", "div"], as_index=False)["amount"].sum()
    by_model = base.groupby(["year", "MODEL_CAT"], as_index=False)["amount"].sum()
    
    years = sorted(base["year"].dropna().unique().tolist())
    
    return {
        "years": years,
        "by_year": by_year.to_dict("records"),
        "by_quarter": by_quarter.to_dict("records"),
        "by_div": by_div.to_dict("records"),
        "by_model": by_model.to_dict("records"),
    }


def aggregate_top_n_with_other(df, label_col, value_col, n=8):
    """Return top-n rows by value_col with the remainder aggregated as 'Other'.
    Only label_col and value_col are preserved; values are summed if duplicates exist.
    """
    if df.empty:
        return df
    work = df[[label_col, value_col]].copy()
    work = work.groupby(label_col, as_index=False)[value_col].sum()
    work = work.sort_values(value_col, ascending=False)
    if len(work) <= n:
        return work
    top = work.iloc[:n].copy()
    other_val = work.iloc[n:][value_col].sum()
    other = pd.DataFrame([{label_col: "Other", value_col: other_val}])
    return pd.concat([top, other], ignore_index=True)

# Create a blank figure.
def create_blank_figure(height=360):
    
    import plotly.graph_objects as go
    
    fig = go.Figure()
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(
        showlegend=False,
        xaxis_showgrid=False,
        yaxis_showgrid=False,
        xaxis_zeroline=False,
        yaxis_zeroline=False,
        margin=dict(t=10, r=10, b=10, l=10),
        height=height,
    )
    return fig

# Format card rewards summary
def format_card_rewards_summary(card_rows):
    
    agg = card_rows.groupby("category")["multiplier"].max().reset_index()

    def keep_row(r):
        cat = str(r["category"]).strip()
        mult = float(r["multiplier"] or 0)
        return cat.lower() in ("allother", "all_other") or mult > 1.0

    agg = agg[agg.apply(keep_row, axis=1)]
    
    agg["is_all"] = agg["category"].str.lower().isin(["allother", "all_other"])
    agg = agg.sort_values(["is_all", "multiplier"], ascending=[True, False])
    # Friendly labels
    label_map = {
        "AllOther": "All Other",
        "allother": "All Other",
        "all_other": "All Other",
        "PhonePlans": "Phone Plans",
        "EVCharging": "EV Charging",
        "PortalHotelsCars": "Portal Hotels/Cars",
        "PortalFlights": "Portal Flights",
    }
    parts = [
        f"{label_map.get(str(cat), str(cat))}: {float(mult):g}x"
        for cat, mult in zip(agg["category"], agg["multiplier"])
    ]
    return " | ".join(parts)
