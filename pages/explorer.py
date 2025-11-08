# Page 1: Delaware State Employee Transactions

# This page reads the full delaware dataset on demand and shows.

# Top 3 cards from the optimizer.
# Chart 1: Bar — spending by category (year dropdown)
# Chart 2: Pie — spending by category (year dropdown)
# Chart 3: Bar — top 10 departments by spend (year dropdown)
# Chart 4: Line — spending over the last two years (daily sum)

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import dash
from dash import dcc, html

from optimize_usr import run_optimization_pure
from utils import prepare_bundle, load_delaware, load_carddata

TITLE = "Credit Card Points Optimizer"
PAGE_TITLE = "Data Explorer"


dash.register_page(
    __name__,
    name=PAGE_TITLE,
    title=f"{PAGE_TITLE} | {TITLE}",
)




def _top_n_with_other(df, label_col, value_col, n=8):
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


def _blank_fig():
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
        height=360,
    )
    return fig





def _figure_year_bar(rows, year="ALL"):
    df = pd.DataFrame(rows)
    if df.empty:
        fig = px.bar(title=None)
        fig.update_layout(
            margin=dict(t=40, r=20, b=40, l=40), height=360, showlegend=False
        )
        fig.update_xaxes(showticklabels=False, title=None)
        return fig
    
    if year != "ALL":
        df = df[df["year"] == year]
        
    df = df.sort_values("year")
    df["amount_mil"] = df["amount"] / 1_000_000.0
    

    df["year"] = df["year"].astype(str)

    fig = px.bar(
        df,
        x="year",
        y="amount_mil",
        color="year",  
        color_discrete_sequence=px.colors.qualitative.Set2,
        title=None,
        text="amount_mil",
    )
    
    fig.update_traces(
        texttemplate="$%{text:,.0f} mil", textposition="auto", cliponaxis=True
    )
    
    
    fig.update_layout(
        uniformtext_minsize=8,
        uniformtext_mode="hide",
        margin=dict(t=40, r=20, b=40, l=40),
        height=360,
        showlegend=False, 
        template="plotly_white",
    )
    
    fig.update_xaxes(title=None, automargin=True)
    fig.update_yaxes(tickprefix="$", ticksuffix=" mil", automargin=True, title="amount")
    return fig


def _figure_quarter_pie(rows, year):
    df = pd.DataFrame(rows)
    if df.empty:
        fig = px.pie(title=None)
        fig.update_layout(
            margin=dict(t=40, r=20, b=40, l=40), height=360, showlegend=False
        )
        return fig
    if year != "ALL":
        df = df[df["year"] == year]
    else:
        df = df.groupby("quarter", as_index=False)["amount"].sum()
    df["amount_mil"] = df["amount"] / 1_000_000.0
    fig = px.pie(
        df,
        names="quarter",
        values="amount_mil",
        title=None,
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_traces(
        textinfo="percent+value",
        texttemplate="%{percent} | $%{value:,.0f} mil",
        hovertemplate="%{label}: $%{value:,.0f} mil (%{percent})",
    )
    fig.update_layout(
        margin=dict(t=40, r=20, b=40, l=40),
        height=360,
        showlegend=False,
        template="plotly_white",
    )
    return fig


def _figure_div_top10(rows, year):
    df = pd.DataFrame(rows)
    if df.empty:
        fig = px.bar(title=None)
        fig.update_layout(
            margin=dict(t=40, r=20, b=40, l=40), height=360, showlegend=False
        )
        fig.update_xaxes(showticklabels=False, title=None)
        return fig
    if year != "ALL":
        df = df[df["year"] == year]
    else:
        df = df.groupby("div", as_index=False)["amount"].sum()
    df = df.sort_values("amount", ascending=False).head(10)
    df["amount_mil"] = df["amount"] / 1_000_000.0
    fig = px.bar(
        df,
        x="div",
        y="amount_mil",
        color="div",
        color_discrete_sequence=px.colors.qualitative.Set2,
        title=None,
        text="amount_mil",
    )
    fig.update_traces(
        texttemplate="$%{text:,.0f} mil", textposition="auto", cliponaxis=True
    )
    fig.update_layout(
        uniformtext_minsize=8,
        uniformtext_mode="hide",
        margin=dict(t=40, r=20, b=40, l=40),
        height=360,
        showlegend=False,
        template="plotly_white",
    )
    fig.update_xaxes(showticklabels=False, title=None, automargin=True)
    fig.update_yaxes(tickprefix="$", ticksuffix=" mil", automargin=True, title="amount")
    return fig


def _figure_model_pie(rows, year):
    df = pd.DataFrame(rows)
    if df.empty:
        fig = px.pie(title=None)
        fig.update_layout(
            height=360, margin=dict(t=40, r=20, b=40, l=40), showlegend=False
        )
        return fig
    if year != "ALL":
        df = df[df["year"] == year]
    else:
        df = df.groupby("MODEL_CAT", as_index=False)["amount"].sum()
    df["amount_mil"] = df["amount"] / 1_000_000.0
    fig = px.pie(
        df,
        names="MODEL_CAT",
        values="amount_mil",
        title=None,
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_traces(
        textinfo="percent+value",
        texttemplate="%{percent} | $%{value:,.0f} mil",
        hovertemplate="%{label}: $%{value:,.0f} mil (%{percent})",
    )
    fig.update_layout(
        height=360,
        margin=dict(t=40, r=20, b=40, l=40),
        showlegend=False,
        template="plotly_white",
    )
    return fig


def layout():
    # empty initial graphs and controls; populate on Explore click
    return html.Div(
        [
            html.Div(
                [
                    html.H2("Delaware State Employee Transactions"),
                    html.Div(
                        "Click Explore Data to load and analyze the full dataset",
                        className="muted",
                    ),
                ],
                className="page-header",
            ),
            html.Div(
                [html.Button("Explore Data", id="explore-btn", className="btn-strong")],
                style={"marginBottom": "12px"},
            ),
            dcc.Store(id="agg-store"),
            html.Div(
                id="top-cards-container",
                style={"marginBottom": "18px"},
                children=[
                    html.Div(
                        "Top cards will appear here after running optimization",
                        className="small-note",
                    )
                ],
            ),
            html.Div(
                [
                    html.Div(
                        [
                            html.H4("Total Spending"),
                            dcc.Dropdown(
                                id="year-1",
                                options=[{"label": "All Years", "value": "ALL"}],
                                value="ALL",
                                clearable=False,
                                style={"width": "50%"},
                            ),
                            dcc.Graph(
                                id="graph-1",
                                figure=_blank_fig(),
                                style={"height": "360px"},
                            ),
                        ],
                        className="card",
                    ),
                    html.Div(
                        [
                            html.H4("Spending by Quarter"),
                            dcc.Dropdown(
                                id="year-2",
                                options=[{"label": "All Years", "value": "ALL"}],
                                value="ALL",
                                clearable=False,
                                style={"width": "50%"},
                            ),
                            dcc.Graph(
                                id="graph-2",
                                figure=_blank_fig(),
                                style={"height": "360px"},
                            ),
                        ],
                        className="card",
                    ),
                ],
                className="card-row",
            ),
            html.Div(
                [
                    html.Div(
                        [
                            html.H4("Top 10 Divisions by Spend"),
                            dcc.Dropdown(
                                id="year-3",
                                options=[{"label": "All Years", "value": "ALL"}],
                                value="ALL",
                                clearable=False,
                                style={"width": "50%"},
                            ),
                            dcc.Graph(
                                id="graph-3",
                                figure=_blank_fig(),
                                style={"height": "360px"},
                            ),
                        ],
                        className="card",
                    ),
                    html.Div(
                        [
                            html.H4("Spending by Category"),
                            dcc.Dropdown(
                                id="year-4",
                                options=[{"label": "All Years", "value": "ALL"}],
                                value="ALL",
                                clearable=False,
                                style={"width": "50%"},
                            ),
                            dcc.Graph(
                                id="graph-4",
                                figure=_blank_fig(),
                                style={"height": "360px"},
                            ),
                        ],
                        className="card",
                    ),
                ],
                className="card-row",
            ),
        ],
        style={"paddingBottom": "80px"},
    )


def register_callbacks(app):
    from dash import Input, Output, State

    @app.callback(
        Output("top-cards-container", "children"),
        Output("year-1", "options"),
        Output("year-1", "value"),
        Output("year-2", "options"),
        Output("year-2", "value"),
        Output("year-3", "options"),
        Output("year-3", "value"),
        Output("year-4", "options"),
        Output("year-4", "value"),
        Output("graph-1", "figure", allow_duplicate=True),
        Output("graph-2", "figure", allow_duplicate=True),
        Output("graph-3", "figure", allow_duplicate=True),
        Output("graph-4", "figure", allow_duplicate=True),
        Output("agg-store", "data"),
        Input("explore-btn", "n_clicks"),
        prevent_initial_call=True,
    )
    def on_explore(n):
        # Build aggregates and run optimizer (overall)
        df = load_delaware(dtype=str)
        bundle = prepare_bundle(df)
        years = bundle.get("years", [])
        year_opts = [{"label": "All Years", "value": "ALL"}] + [
            {"label": str(int(y)), "value": int(y)} for y in years if pd.notna(y)
        ]
        year_opts_allonly = [{"label": "All Years", "value": "ALL"}]
        # figures for ALL by default
        fig1 = _figure_year_bar(bundle["by_year"], "ALL")  
        fig2 = _figure_quarter_pie(bundle["by_quarter"], "ALL")
        fig3 = _figure_div_top10(bundle["by_div"], "ALL")
        fig4 = _figure_model_pie(bundle["by_model"], "ALL")

        # Use the pure optimizer API to compute overall top-N cards for the full dataset
        # Load canonical card data via utils loader so behavior is centralized
        card_df = load_carddata()
        res = run_optimization_pure(
            txn_df_or_path=df,
            carddata_path_or_df=card_df,
            entity_level="ALL",
            top_n=3,
        )
        top_cards = res.get("top_cards") or []
        if not top_cards:
            top_children = [
                html.Div("No optimal solution found", className="small-note")
            ]
        else:
            items = []
            for t in top_cards:
                label = f"{t['card']}: ${t.get('gross_return_$', 0):,.2f}"
                items.append(html.Div(label, className="card-placeholder"))
            top_children = html.Div(items, className="top-cards")

        return (
            top_children,
            year_opts_allonly,
            "ALL",
            year_opts,
            "ALL",
            year_opts,
            "ALL",
            year_opts,
            "ALL",
            fig1,
            fig2,
            fig3,
            fig4,
            bundle,
        )

    @app.callback(
        Output("graph-1", "figure"),
        Input("year-1", "value"),
        State("agg-store", "data"),
    )
    def update_chart1(year, data):
        if not data:
            return _blank_fig()
        return _figure_year_bar(data.get("by_year", []), year or "ALL")

    @app.callback(
        Output("graph-2", "figure"),
        Input("year-2", "value"),
        State("agg-store", "data"),
    )
    def update_chart2(year, data):
        if not data:
            return _blank_fig()
        return _figure_quarter_pie(data.get("by_quarter", []), year or "ALL")

    @app.callback(
        Output("graph-3", "figure"),
        Input("year-3", "value"),
        State("agg-store", "data"),
    )
    def update_chart3(year, data):
        if not data:
            return _blank_fig()
        return _figure_div_top10(data.get("by_div", []), year or "ALL")

    @app.callback(
        Output("graph-4", "figure"),
        Input("year-4", "value"),
        State("agg-store", "data"),
    )
    def update_chart4(year, data):
        if not data:
            return _blank_fig()
        return _figure_model_pie(data.get("by_model", []), year or "ALL")
