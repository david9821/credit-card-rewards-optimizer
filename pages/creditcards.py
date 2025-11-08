import dash
from dash import dcc, html, dash_table
import dash_bootstrap_components as dbc

import pandas as pd
from utils import load_carddata

TITLE = "Credit Card Points Optimizer"
PAGE_TITLE = "Credit Cards"


dash.register_page(
    __name__,
    name=PAGE_TITLE,
    title=f"{PAGE_TITLE} | {TITLE}",
)

# layout = [
#     html.H2("TESTING")
# ]



# Helper function to summarize rewards for a single card
def summarize_rewards(card_rows):
    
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
    return " | ".join(parts[:8])  # cap to 8 items for readability

# Function to read and normalize card data from CSV
def read_cards():
    
    raw = load_carddata()
    raw.columns = [c.strip() for c in raw.columns]
    rows = []
    for card, sub in raw.groupby("card_name", sort=True):
        issuer = sub["issuer"].iloc[0]
        fee = sub["annual_fee"].iloc[0]
        pv = sub["point_value"].iloc[0] if "point_value" in sub.columns else None
        rewards = summarize_rewards(sub[["category", "multiplier"]].copy())
        rows.append(
            {
                "name": card,
                "issuer": issuer,
                "fee": fee,
                "point_value": pv,
                "rewards": rewards,
            }
        )
    return pd.DataFrame(rows)


def layout():
    df = read_cards()
    # Filters
    issuers = sorted(df["issuer"].dropna().unique())
    layout_filters = html.Div(
        [
            html.Label("Issuer:"),
            dcc.Dropdown(
                id="issuer-filter",
                options=[{"label": issuer, "value": issuer} for issuer in issuers],
                multi=True,
                placeholder="Select issuer(s)",
                style={"width": "220px"},
            ),
            html.Label("Annual Fee:"),
            dcc.RadioItems(
                id="fee-radio",
                options=[
                    {"label": "All", "value": "all"},
                    {"label": "Zero Fee", "value": "zero"},
                    {"label": "Non-Zero Fee", "value": "nonzero"},
                ],
                value="all",
                labelStyle={"display": "inline-block", "marginRight": "16px"},
                style={"marginBottom": "8px"},
            ),
            html.Label("Sort by:"),
            dcc.Dropdown(
                id="sort-by",
                options=[
                    {"label": "Card Name", "value": "name"},
                    {"label": "Issuer", "value": "issuer"},
                    {"label": "Annual Fee", "value": "fee"},
                    {"label": "Point Value", "value": "point_value"},
                ],
                value="name",
                clearable=False,
                style={"width": "220px"},
            ),
            dcc.Checklist(
                id="sort-desc",
                options=[{"label": "Descending", "value": "desc"}],
                value=[],
                style={"marginLeft": "8px"},
            ),
        ],
        style={
            "display": "flex",
            "gap": "32px",
            "flexWrap": "wrap",
            "marginBottom": "24px",
        },
    )

    # Table columns
    columns = [
        {"name": "Card Name", "id": "name"},
        {"name": "Issuer", "id": "issuer"},
        {
            "name": "Annual Fee",
            "id": "fee",
            "type": "numeric",
            "format": {"specifier": "$,.0f"},
        },
        # {
        #     "name": "Point Value ($/pt)",
        #     "id": "point_value",
        #     "type": "numeric",
        #     "format": {"specifier": ".3f"},
        # },
        {"name": "Rewards Summary", "id": "rewards"},
    ]

    table = dash_table.DataTable(
        id="cards-table",
        columns=columns,
        data=df.to_dict("records"),
        page_size=20,
        style_table={"overflowX": "auto", "minWidth": "900px"},
        style_cell={
            "textAlign": "left",
            "padding": "8px",
            "maxWidth": "220px",
            "whiteSpace": "normal",
        },
        style_header={"fontWeight": "bold", "background": "#f3f4f6"},
        style_cell_conditional=[
            {"if": {"column_id": "issuer"}, "maxWidth": "176px"},
            {"if": {"column_id": "fee"}, "maxWidth": "132px"},
            # {"if": {"column_id": "point_value"}, "maxWidth": "176px"},
            {
                "if": {"column_id": "rewards"},
                "maxWidth": "320px",
                "whiteSpace": "normal",
            },
        ],
        sort_action="none",
        filter_action="none",
    )

    return html.Div(
        [
            html.H2("Credit Cards"),
            layout_filters,
            table,
        ]
    )


def register_callbacks(app):
    from dash import Input, Output

    @app.callback(
        Output("cards-table", "data"),
        Input("issuer-filter", "value"),
        Input("fee-radio", "value"),
        Input("sort-by", "value"),
        Input("sort-desc", "value"),
    )
    def update_table(issuer_vals, fee_radio, sort_by, sort_desc):
        df = read_cards()
        # Filter by issuer
        if issuer_vals:
            df = df[df["issuer"].isin(issuer_vals)]
        # Filter by annual fee radio
        if fee_radio == "zero":
            df = df[df["fee"] == 0]
        elif fee_radio == "nonzero":
            df = df[df["fee"] > 0]
        # Sort
        ascending = not (sort_desc and "desc" in sort_desc)
        if sort_by:
            df = df.sort_values(by=sort_by, ascending=ascending)
        return df.to_dict("records")


layout()


