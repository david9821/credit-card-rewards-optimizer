####  Utility functions for data loading, parsing, and processing. It also prepares data for charts and displays.

import base64
import io
import os

import pandas as pd

import config.constants as const


# Helper fn to get absolute file path in data/ directory.
def get_file_path(filename):
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    return os.path.join(data_dir, filename)


# Helper fn to load a CSV file and return as DataFrame.
def load_data(name):
    return pd.read_csv(get_file_path(name))


# Helper fn to parse 'contents' from dcc.Upload.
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


# Helper fn to load a sample transactions CSV.
def load_sample_txns(name="sample_txns_1.csv"):
    return pd.read_csv(get_file_path(name), dtype=str)


# Helper fn to standardize category names.
def canonical(cat):
    if pd.isna(cat):
        return "all_other"

    s = str(cat).strip().lower().replace(" ", "").replace("-", "").replace("/", "")
    return const.CATEGORY_ALIAS.get(s, s if s in const.CANONICAL_CATS else "all_other")


# Helper fn to infer rewards program from issuer if missing.
def infer_program(row):
    if "program" in row and pd.notnull(row["program"]) and str(row["program"]).strip():
        return str(row["program"]).strip().upper()

    issuer = str(row.get("issuer", "")).strip().lower()
    return const.PROGRAM_BY_ISSUER.get(issuer, "CASH")


# Helper fn to ensure all cards have 'all_other' category.
def inject_all_other_if_missing(df_cards):
    have = set(df_cards.loc[df_cards["category"] == "all_other", "card_name"])
    all_cards = set(df_cards["card_name"])
    missing = sorted(all_cards - have)
    if not missing:
        return df_cards
    base = (
        df_cards[df_cards["card_name"].isin(missing)]
        .sort_values("card_name")
        .drop_duplicates(subset=["card_name"])
        .copy()
    )
    base["category"] = "all_other"
    base["multiplier"] = 1.0
    return pd.concat([df_cards, base], ignore_index=True)


# Helper fn to load and process card data from CardData.csv.
def get_cards_table():
    df = load_data(const.CARD_DATA_CSV)
    df.columns = [c.strip().lower() for c in df.columns]

    missing = const.REQUIRED_CARD_COLS - set(df.columns)
    if missing:
        raise ValueError(f"Card CSV missing columns: {sorted(missing)}")

    for c in ("annual_fee", "point_value", "multiplier"):
        df[c] = (
            df[c]
            .astype(str)
            .str.replace(",", "", regex=False)
            .replace({"": "None", "nan": "None"})
            .replace("None", None)
        ).astype(float)

    df["category"] = df["category"].map(canonical)

    if "program" in df.columns:
        df["program"] = df["program"].astype(str).str.strip().str.upper()
    else:
        df["program"] = df.apply(infer_program, axis=1)

    df = inject_all_other_if_missing(df)

    cards = {}
    for card, sub in df.groupby("card_name", sort=True):
        rate = dict(zip(sub["category"], sub["multiplier"].fillna(1.0)))
        cards[card] = {
            "program": sub["program"].iloc[0],
            "fee": float(sub["annual_fee"].iloc[0] or 0.0),
            "point_value": (
                float(sub["point_value"].iloc[0])
                if pd.notnull(sub["point_value"].iloc[0])
                else None
            ),
            "rate": rate,
        }

    return cards


# Helper fn to create a series object for ENTITY column. Used for optimization.
def entity_series(df, level):
    if isinstance(level, str) and level.strip().lower() == "all":
        return pd.Series(["ALL_USERS"] * len(df), name="ENTITY")
    if level in df.columns:
        return df[level].rename("ENTITY")
    raise KeyError(
        f"ENTITY_LEVEL '{level}' not found in transactions: {list(df.columns)}"
    )


# Helper fn to load and prepare transaction data for optimization.
def load_txns(filename_or_df, entity_level="ALL"):
    if isinstance(filename_or_df, str):
        df = load_data(filename_or_df)
    else:
        df = filename_or_df.copy()

    df["MERCHANDISE_AMT"] = (
        df["MERCHANDISE_AMT"]
        .astype(str)
        .str.replace(",", "", regex=False)
        .astype(float)
    )

    try:
        cols_up = [c.upper() for c in df.columns]
        if "DEPT_NAME" in cols_up or "DIV_NAME" in cols_up:
            mapping = const.DELWARE_CAT_MAP
        else:
            mapping = const.USER_CAT_MAP
    except Exception:
        mapping = const.USER_CAT_MAP

    df["MODEL_CAT"] = df["CAT_DESCR"].map(mapping).fillna("all_other").map(canonical)
    df["ENTITY"] = entity_series(df, entity_level)

    return df[["ENTITY", "MODEL_CAT", "MERCHANDISE_AMT"]]


# Helper fn to prepare data for charts on explorer page.
def prepare_bundle(df):
    df = df.copy()

    df["TRANS_DT"] = pd.to_datetime(df["TRANS_DT"])
    df["MERCHANDISE_AMT"] = pd.to_numeric(df["MERCHANDISE_AMT"], errors="coerce")
    df["FISCAL_YEAR"] = pd.to_numeric(df["FISCAL_YEAR"], errors="coerce")
    df["FISCAL_PERIOD"] = pd.to_numeric(df["FISCAL_PERIOD"], errors="coerce")

    df = df.dropna(subset=["TRANS_DT", "MERCHANDISE_AMT"])

    base = df.rename(
        columns={
            "TRANS_DT": "date",
            "MERCHANDISE_AMT": "amount",
            "DIV_NAME": "div",
            "CAT_DESCR": "cat_descr",
            "FISCAL_YEAR": "year",
        }
    )

    base["quarter"] = pd.cut(
        df["FISCAL_PERIOD"],
        bins=[0, 3, 6, 9, 12],
        labels=["Q1", "Q2", "Q3", "Q4"],
        include_lowest=True,
    )

    base["MODEL_CAT"] = base["cat_descr"].map(const.DELWARE_CAT_MAP).fillna("all_other")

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


# Helper fn to create a blank Plotly figure.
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


# Helper fn to format card rewards summary for display on app.
def format_card_rewards_summary(card_rows):
    agg = card_rows.groupby("category")["multiplier"].max().reset_index()

    def keep_row(r):
        cat = str(r["category"]).strip()
        mult = float(r["multiplier"] or 0)
        return cat.lower() in ("allother", "all_other") or mult > 1.0

    agg = agg[agg.apply(keep_row, axis=1)]

    agg["is_all"] = agg["category"].str.lower().isin(["allother", "all_other"])
    agg = agg.sort_values(["is_all", "multiplier"], ascending=[True, False])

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


# helper fn to get the image file name for a given card name
def get_card_image_file(card_name):
    card_name_map = {
        # American Express Cards
        "Blue Cash Preferred": "amex_bluecashpreferred.png",
        # Bank of America Cards
        "Premium Rewards Elite Credit Card": "boa_premiumrewardselite.png",
        "Unlimited Cash Rewards Credit Card": "boa_unlimitedcashrewards.png",
        "Premium Rewards Credit Card": "boa_premiumrewards.png",
        # Capital One Cards
        "SavorOne (Fair Credit)": "co_savoronefaircredit.png",
        "SavorOne": "co_savorone.png",
        "Savor Student": "co_savorstudent.png",
        "Savor": "co_savor.png",
        "QuicksilverOne": "co_quicksilverone.png",
        "VentureOne": "co_ventureone.png",
        "Quicksilver Secured": "co_quicksilversecured.png",
        "Quicksilver": "co_quicksilver.png",
        "Quicksilver Student": "co_quicksilverstudent.png",
        "Journey Student": "co_journey.png",
        "Venture": "co_venture.png",
        "Venture X": "co_venturex.png",
        # Chase Cards
        "Freedom Unlimited": "chase_freedomunlimited.png",
        "Freedom Flex": "chase_freedomflex.png",
        "Sapphire Preferred": "chase_sapphirepreferred.png",
        "Sapphire Reserve": "chase_sapphirereserve.png",
        # Citi Cards
        "Double Cash": "citi_doublecash.png",
        "Strata Premier": "citi_stratapremier.png",
        "Strata": "citi_strata.png",
        "Strata Elite": "citi_strataelite.png",
        # Discover Cards
        "it Chrome": "disc_itchrome.png",
        # Wells Fargo Cards
        "Active Cash": "wf_activecash.png",
        "Attune": "wf_attune.png",
        "Autograph": "wf_autograph.png",
        "Autograph Journey": "wf_autograph_journey.png",
        "Cash Wise Visa": "wf_cashwise.png",
    }
    return card_name_map.get(card_name, "generic_card.png")
