# Helper functions for data parsing and processing.
# Parses the uploaded file from dcc.Upload.

import base64
import io
import os
import json

import pandas as pd


def get_data_path(filename):
    """Return absolute path to a file under the package `data/` directory.

    Example: get_data_path('CardData.csv') -> '/.../project/data/CardData.csv'
    """
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    return os.path.join(data_dir, filename)

# Parse the `contents` payload coming from `dcc.Upload`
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


def detect_columns(df):
    """Flexible detection of common column names used across datasets."""
    cols = {c.lower(): c for c in df.columns}

    def pick(cands, default=None):
        for c in cands:
            if c.lower() in cols:
                return cols[c.lower()]
        return default

    date_col = pick(["post_date", "txn_date", "transaction_date", "date", "post_dt"]) or next(iter(df.columns))
    amt_col = pick(["merchandise_amt", "amount", "amt"]) or next(iter(df.columns))
    div_col = pick(["div_name", "dept_name", "department", "dept"]) or next(iter(df.columns))
    cat_col = pick(["cat_descr", "category", "model_cat"]) or next(iter(df.columns))
    fiscal_year_col = pick(["fiscal_year", "year"])  # optional
    fiscal_qtr_col = pick(["fiscal_qtr", "quarter", "qtr"])  # optional
    fiscal_period_col = pick(["fiscal_period", "period", "fiscal_month", "month"])  # optional
    return (
        date_col,
        amt_col,
        div_col,
        cat_col,
        fiscal_year_col,
        fiscal_qtr_col,
        fiscal_period_col,
    )


def load_cat_map(path_or_none=None):
    """Load category mapping JSON (returns dict). If path_or_none is None,
    reads from data/cat_map.json in the project directory.
    """
    if path_or_none is None:
        cat_map_path = get_data_path("cat_map.json")
    else:
        cat_map_path = path_or_none
    try:
        with open(cat_map_path, "r") as f:
            return json.load(f)
    except Exception:
        return {}


def load_carddata(path_or_df=None):
    """Load CardData.csv as a pandas DataFrame.

    Accepts either a path, a DataFrame, or None (uses default data/CardData.csv).
    """
    if path_or_df is None:
        path_or_df = get_data_path("CardData.csv")
    if isinstance(path_or_df, (str, bytes)):
        df = pd.read_csv(path_or_df)
    else:
        df = path_or_df.copy()
    df.columns = [c.strip() for c in df.columns]
    return df


def load_delaware(path_or_df=None, dtype=None):
    """Load the delaware sample transactions as a DataFrame.

    If path_or_df is None, reads from data/delaware_sample.csv. If a DataFrame
    is supplied, returns a copy. `dtype` is forwarded to pd.read_csv when a path
    is used.
    """
    if path_or_df is None:
        path_or_df = get_data_path("delaware_sample.csv")
    if isinstance(path_or_df, (str, bytes)):
        return pd.read_csv(path_or_df, dtype=dtype)
    else:
        return path_or_df.copy()


def load_sample_txns(name="sample_txns_1.csv"):
    """Load one of the sample transaction CSVs from the data folder.

    Example: load_sample_txns('sample_txns_2.csv')
    """
    return pd.read_csv(get_data_path(name), dtype=str)


def prepare_bundle(path_or_df):
    """Read transactions (path or DataFrame) and return the same bundle used by explorer.

    Returns dict with keys: years, by_year, by_quarter, by_div, by_model
    """
    # read raw; keep strings then coerce
    if isinstance(path_or_df, (str, bytes)):
        df = pd.read_csv(path_or_df, dtype=str)
    else:
        df = path_or_df.copy()

    date_col, amt_col, div_col, cat_col, fy_col, fq_col, fp_col = detect_columns(df)

    # amount
    amt = (
        df[amt_col]
        .astype(str)
        .str.replace(",", "", regex=False)
        .replace({"": None, "nan": None})
        .astype(float)
    )

    # date
    date = pd.to_datetime(df[date_col], errors="coerce")
    base = pd.DataFrame(
        {
            "date": date,
            "amount": amt,
            "div": df[div_col].astype(str),
            "cat_descr": df[cat_col].astype(str),
        }
    ).dropna(subset=["date", "amount"])  # ensure valid rows only

    # Year and Quarter
    if fy_col and fy_col in df.columns:
        base["year"] = pd.to_numeric(df[fy_col], errors="coerce").astype("Int64")
    else:
        base["year"] = base["date"].dt.year

    # Quarter: prefer fiscal period -> derive Q1..Q4; else use existing fiscal quarter; else from calendar month
    def assign_quarter(month):
        try:
            m = int(month)
        except Exception:
            return None
        if m in (1, 2, 3):
            return "Q1"
        elif m in (4, 5, 6):
            return "Q2"
        elif m in (7, 8, 9):
            return "Q3"
        elif m in (10, 11, 12):
            return "Q4"
        else:
            return None

    if fp_col and fp_col in df.columns:
        base["quarter"] = df[fp_col].apply(assign_quarter)
    elif fq_col and fq_col in df.columns:
        base["quarter"] = df[fq_col].astype(str)
    else:
        base["quarter"] = "Q" + base["date"].dt.quarter.astype(str)
    base["quarter"] = pd.Categorical(base["quarter"], categories=["Q1", "Q2", "Q3", "Q4"], ordered=True)

    # Category mapping from JSON (data folder relative to project root)
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    cat_map_path = os.path.join(data_dir, "cat_map.json")
    try:
        with open(cat_map_path, "r") as f:
            mapping = json.load(f)
    except Exception:
        mapping = {}
    base["MODEL_CAT"] = base["cat_descr"].map(mapping).fillna("all_other")

    # aggregates
    by_year = base.groupby("year", as_index=False)["amount"].sum()
    by_quarter = base.groupby(["year", "quarter"], as_index=False)["amount"].sum()
    by_div = base.groupby(["year", "div"], as_index=False)["amount"].sum()
    by_model = base.groupby(["year", "MODEL_CAT"], as_index=False)["amount"].sum()

    years = [y for y in sorted(pd.Series(base["year"]).dropna().unique().tolist())]
    return {
        "years": years,
        "by_year": by_year.to_dict("records"),
        "by_quarter": by_quarter.to_dict("records"),
        "by_div": by_div.to_dict("records"),
        "by_model": by_model.to_dict("records"),
    }
