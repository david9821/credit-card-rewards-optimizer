# Page 2: Credit Card Optimizer
#
# Upload transactions and display line + pie charts with dropdowns. An Optimize
# button runs the dummy optimizer and shows results in an offcanvas.

import dash
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from dash import Input, Output, State, callback_context, dcc, html
from layout import gt_colors

from optimization_engine import run_optimization
from utilities import get_card_image_file, load_sample_txns, parse_contents

TITLE = "Credit Card Points Optimizer"
PAGE_TITLE = "Optimizer"

dash.register_page(
    __name__,
    name=PAGE_TITLE,
    title=f"{PAGE_TITLE} | {TITLE}",
)


def layout():
    uploader = dcc.Upload(
        id="upload-data",
        children=html.Div(["Drag and Drop or ", html.A("Select Files")]),
        style={
            "width": "100%",
            "height": "60px",
            "lineHeight": "60px",
            "borderWidth": "1px",
            "borderStyle": "dashed",
            "borderRadius": "5px",
            "textAlign": "center",
            "margin": "10px",
        },
        # Do not allow multiple files to be uploaded
        multiple=False,
    )

    # Sample data selector
    sample_selector = html.Div(
        id="sample-selector-container",
        children=[
            html.Label(
                "Or try a sample dataset:",
                style={"fontWeight": "500", "marginBottom": "8px"},
            ),
            dbc.Row(
                [
                    dbc.Col(
                        [
                            dcc.Dropdown(
                                id="sample-selector",
                                options=[
                                    {
                                        "label": "Sample Dataset 1",
                                        "value": "sample_txns_1.csv",
                                    },
                                    {
                                        "label": "Sample Dataset 2",
                                        "value": "sample_txns_2.csv",
                                    },
                                    {
                                        "label": "Sample Dataset 3",
                                        "value": "sample_txns_3.csv",
                                    },
                                    {
                                        "label": "Sample Dataset 4",
                                        "value": "sample_txns_4.csv",
                                    },
                                ],
                                placeholder="Select a sample dataset...",
                                clearable=True,
                                style={"width": "100%"},
                            )
                        ],
                        width=8,
                    ),
                    dbc.Col(
                        [
                            dbc.Button(
                                "Load Sample",
                                id="load-sample-btn",
                                color="secondary",
                                outline=True,
                                className="w-100",
                                disabled=True,
                            )
                        ],
                        width=4,
                    ),
                ]
            ),
        ],
        style={"margin": "20px 10px"},
    )

    # Two chart sections, each with its own dropdown
    line_section = html.Div(
        [
            html.Div(
                [
                    dcc.Dropdown(
                        id="line-mode",
                        options=[
                            {"label": "Spending Over Time", "value": "month"},
                        ],
                        value="month",
                        clearable=False,
                        style={"width": "70%"},
                    )
                ],
                className="chart-controls",
            ),
            html.Div(id="line-chart-container"),
        ],
        className="chart-box",
    )

    pie_section = html.Div(
        [
            html.Div(
                [
                    dcc.Dropdown(
                        id="pie-mode",
                        options=[
                            {"label": "Spending by Category", "value": "category"},
                            {"label": "Spending by Weekday", "value": "weekday"},
                        ],
                        value="category",
                        clearable=False,
                        style={"width": "70%"},
                    )
                ],
                className="chart-controls",
            ),
            html.Div(id="pie-chart-container"),
        ],
        className="chart-box",
    )

    optimize_btn = html.Button("Optimize", id="optimize-btn", className="btn-strong")

    tab1 = dbc.Tab(
        label="Insights",
        tab_id="insights",
        children=[
            dbc.Row(
                [
                    dbc.Col(
                        [
                            # Content for the first column
                            pie_section
                        ],
                        width=6,
                    ),  # This column takes up 6 out of 12 columns
                    dbc.Col(
                        [
                            # Content for the second column
                            line_section
                        ],
                        width=6,
                    ),  # This column takes up 6 out of 12 columns
                ]
            )
        ],
        className="mt-4"
    )

    tab2 = dbc.Tab(
        label="Recommendations",
        tab_id="recommendations",
        children=[
            dbc.Row(
                [
                    dbc.Col(
                        [
                            # Content for the first column
                            # pie_section
                        ],
                        width=6,
                    ),  # This column takes up 6 out of 12 columns
                    dbc.Col(
                        [
                            # Content for the second column
                            # line_section
                        ],
                        width=6,
                    ),  # This column takes up 6 out of 12 columns
                ]
            ),
            # Container where optimization results will be rendered
            html.Div(id="recommendations-container", style={"marginTop": "16px"}),
        ],
        className="mt-4"
    )

    tabs = dbc.Tabs([tab1, tab2], id="main-tabs", active_tab="insights")


    page_layout = [
        html.H3("Credit Card Points Optimizer"),
        html.H4("Instructions:"),
        html.Ol(
            [
                html.Li(
                    "Upload your credit card transactions file to see a summary of your spending."
                ),
                html.Li(
                    "Click the 'Optimize' buttom to view credit card recommendations tailored to your spending habits."
                ),
            ]
        ),
        html.Hr(),
        uploader,
        html.Div(id="upload-msg", style={"display": "none"}),
        sample_selector,
        html.Div([optimize_btn], className="optimize-container"),
        html.Hr(),
        html.Div(tabs),
    ]

    return page_layout


def _prepare_agg(df):
    """Aggregate df into monthly timeseries for line chart.
    Returns data grouped by month with month numbers only, and date range for title.
    """
    df = df.copy()

    df["DATE"] = pd.to_datetime(df["DATE"], errors="coerce")
    df = df.dropna(subset=["DATE"])
    df["MERCHANDISE_AMT"] = pd.to_numeric(
        df["MERCHANDISE_AMT"], errors="coerce"
    ).fillna(0.0)

    # Group by year-month and create month number labels
    df["year_month"] = df["DATE"].dt.to_period("M")
    df["month_num"] = df["DATE"].dt.strftime("%m")  # e.g., "01", "02"

    s = (
        df.groupby(["year_month", "month_num"], as_index=False)["MERCHANDISE_AMT"]
        .sum()
        .sort_values("year_month")
    )

    s = s.rename(columns={"MERCHANDISE_AMT": "amount", "month_num": "period"})

    min_date = df["DATE"].min()
    max_date = df["DATE"].max()
    date_range = f"{min_date.strftime('%m/%Y')} - {max_date.strftime('%m/%Y')}"

    result = s[["period", "amount"]]

    return result, date_range


##### CALLBACKS #####


def register_callbacks(app):
    @app.callback(
        Output("upload-data", "contents"),
        Output("upload-data", "filename"),
        Output("main-tabs", "active_tab", allow_duplicate=True),
        Input("load-sample-btn", "n_clicks"),
        State("sample-selector", "value"),
        prevent_initial_call=True,
    )
    def load_sample_data(n_clicks, sample_name):
        """Load selected sample transaction file and convert to upload format."""
        if not n_clicks or not sample_name:
            return dash.no_update, dash.no_update, dash.no_update

        try:
            # Load the sample CSV
            df = load_sample_txns(sample_name)

            # Clean up: remove rows that are duplicate headers
            # (Some sample files might have header rows in the data)
            header_cols = df.columns.tolist()
            # Filter out rows where all values match the header
            df = df[
                ~df.apply(
                    lambda row: all(
                        str(row[col]).strip() == col for col in header_cols
                    ),
                    axis=1,
                )
            ]

            # Reset index after filtering
            df = df.reset_index(drop=True)

            # Convert DataFrame to CSV string
            csv_string = df.to_csv(index=False)

            # Encode to base64 (mimicking dcc.Upload format)
            import base64

            encoded = base64.b64encode(csv_string.encode()).decode()

            # Create the data URL format that dcc.Upload expects
            contents = f"data:text/csv;base64,{encoded}"

            # Return contents, filename, and switch to insights tab
            return contents, sample_name, "insights"
        except Exception as e:
            print(f"Error loading sample: {e}")
            return dash.no_update, dash.no_update, dash.no_update

    @app.callback(
        Output("line-chart-container", "children"),
        Output("pie-chart-container", "children"),
        Input("upload-data", "contents"),
        Input("upload-data", "filename"),
        Input("line-mode", "value"),
        Input("pie-mode", "value"),
    )
    def update_charts(contents, filename, line_mode, pie_mode):
        # Return placeholder if no data uploaded
        if not contents:
            line_placeholder = html.Div(
                "No data uploaded. Please upload a file to see the chart.",
                style={"textAlign": "center", "color": "#888", "padding": "60px"},
            )
            pie_placeholder = html.Div(
                "No data uploaded. Please upload a file to see the chart.",
                style={"textAlign": "center", "color": "#888", "padding": "60px"},
            )
            return line_placeholder, pie_placeholder

        try:
            # Parse uploaded file
            df = parse_contents(contents, filename)

            # Normalize column names: handle both lowercase and uppercase
            # Create a case-insensitive mapping
            col_mapping = {}
            for col in df.columns:
                lower_col = col.lower()
                if lower_col == "date":
                    col_mapping[col] = "DATE"
                elif lower_col == "merchant":
                    col_mapping[col] = "MERCHANT"
                elif lower_col in ["amount", "merchandise_amt"]:
                    col_mapping[col] = "MERCHANDISE_AMT"
                elif lower_col in ["category", "cat_descr"]:
                    col_mapping[col] = "CAT_DESCR"

            df = df.rename(columns=col_mapping)

            # Validate required columns for charts
            required_cols = ["DATE", "MERCHANDISE_AMT"]  # Only need these for charts
            missing = [col for col in required_cols if col not in df.columns]
            if missing:
                error_msg = f"Missing required columns: {', '.join(missing)}"
                return (
                    html.Div(
                        error_msg,
                        style={
                            "textAlign": "center",
                            "color": "#b91c1c",
                            "padding": "60px",
                        },
                    ),
                    html.Div(
                        error_msg,
                        style={
                            "textAlign": "center",
                            "color": "#b91c1c",
                            "padding": "60px",
                        },
                    ),
                )

        except Exception as e:
            error_msg = f"Error parsing file: {str(e)}"
            error_div = html.Div(
                error_msg,
                style={"textAlign": "center", "color": "#b91c1c", "padding": "60px"},
            )
            return error_div, error_div

        # Prepare line chart - monthly spending over time
        line_agg, date_range = _prepare_agg(df)

        fig_line = px.line(
            line_agg,
            x="period",
            y="amount",
            title=f"Spending Over Time ({date_range})",
            markers=True,
            # color_discrete_sequence=px.colors.qualitative.Set2,
            color_discrete_sequence=gt_colors,
        )
        fig_line.update_layout(
            height=400,
            template="plotly_white",
            xaxis=dict(
                tickangle=0,  # Keep labels horizontal, not slanted
                tickmode="linear",  # Show all ticks
            ),
        )

        # Prepare pie chart
        try:
            if pie_mode == "category":
                # Check if CAT_DESCR column exists
                if "CAT_DESCR" not in df.columns:
                    fig_pie = px.pie(
                        values=[1],
                        names=["No category data"],
                        title="Category data not available",
                    )
                else:
                    pie_agg = df.groupby("CAT_DESCR", as_index=False)[
                        "MERCHANDISE_AMT"
                    ].sum()
                    fig_pie = px.pie(
                        pie_agg,
                        names="CAT_DESCR",
                        values="MERCHANDISE_AMT",
                        title="Spending by Category",
                        # color_discrete_sequence=px.colors.qualitative.Set2,
                        color_discrete_sequence=gt_colors,
                    )
            elif pie_mode == "weekday":
                df["weekday"] = pd.to_datetime(df["DATE"]).dt.day_name()
                pie_agg = df.groupby("weekday", as_index=False)["MERCHANDISE_AMT"].sum()
                fig_pie = px.pie(
                    pie_agg,
                    names="weekday",
                    values="MERCHANDISE_AMT",
                    title="Spending by Weekday",
                    # color_discrete_sequence=px.colors.qualitative.Set2,
                    color_discrete_sequence=gt_colors,
                )
            fig_pie.update_layout(height=400, template="plotly_white")
        except Exception as e:
            # If pie chart fails, show error message
            fig_pie = px.pie(
                values=[1],
                names=[f"Error: {str(e)}"],
                title="Error creating pie chart",
            )
            fig_pie.update_layout(height=400, template="plotly_white")

        return dcc.Graph(figure=fig_line), dcc.Graph(figure=fig_pie)

    # Callback to hide uploader when data is uploaded
    @app.callback(
        Output("upload-data", "style"),
        Output("upload-msg", "children"),
        Output("upload-msg", "style"),
        Output("sample-selector-container", "style"),
        Input("upload-data", "contents"),
        State("upload-data", "filename"),
        State("upload-data", "style"),
        prevent_initial_call=False,
    )
    def hide_uploader_on_upload(contents, filename, current_style):
        style = dict(current_style) if current_style else {}

        if not contents:
            style.pop("display", None)
            return style, "", {"display": "none"}, {"margin": "20px 10px"}

        style["display"] = "none"

        filename_text = filename or "your file"
        msg = html.Div(
            [
                html.H5("Data Received..."),
                html.P(f"You uploaded {filename_text}."),
                html.P(
                    [
                        "and now you can click ",
                        html.Span(
                            "Optimize",
                            style={"fontWeight": "bold", "fontSize": "1.2em"},
                        ),
                        " button to see the result",
                    ]
                ),
            ],
            style={"textAlign": "center", "padding": "12px"},
        )

        return (
            style,
            msg,
            {"display": "block", "textAlign": "center", "padding": "12px"},
            {"display": "none"},  # Hide sample selector when file is uploaded
        )

    @app.callback(
        Output("load-sample-btn", "disabled"),
        Output("load-sample-btn", "style"),
        Input("sample-selector", "value"),
        State("load-sample-btn", "style"),
    )
    def toggle_load_button(sample_value, current_style):
        enabled = sample_value is not None
        style = dict(current_style) if current_style else {}

        if enabled:
            style["backgroundColor"] = "#b3a369"
            style["color"] = "white"
            style["borderColor"] = "#b3a369"
        else:
            style["backgroundColor"] = "#d9ceb0"
            style["color"] = "#8a7a4d"
            style["borderColor"] = "#d9ceb0"

        return (not enabled), style

    @app.callback(
        Output("recommendations-container", "children"),
        Output("main-tabs", "active_tab"),
        Input("optimize-btn", "n_clicks"),
        State("upload-data", "contents"),
        State("upload-data", "filename"),
    )
    def handle_optimization(n_clicks, contents, filename):
        ctx = callback_context
        # If not triggered or no clicks yet, return placeholder and don't change tab
        if not ctx.triggered or not n_clicks:
            placeholder = html.Div(
                "Upload data and click Optimize to see recommendations.",
                style={"textAlign": "center", "color": "#888", "padding": "20px"},
            )
            return placeholder, dash.no_update

        # If no uploaded contents, show message in recommendations tab
        if not contents:
            return (
                html.Div(html.P("Please upload data first", className="muted")),
                "recommendations",
            )

        try:
            # Parse uploaded file
            df = parse_contents(contents, filename)

            # Normalize column names: handle both lowercase and uppercase
            # Create a case-insensitive mapping
            col_mapping = {}
            for col in df.columns:
                lower_col = col.lower()
                if lower_col == "date":
                    col_mapping[col] = "DATE"
                elif lower_col == "merchant":
                    col_mapping[col] = "MERCHANT"
                elif lower_col in ["amount", "merchandise_amt"]:
                    col_mapping[col] = "MERCHANDISE_AMT"
                elif lower_col in ["category", "cat_descr"]:
                    col_mapping[col] = "CAT_DESCR"

            df = df.rename(columns=col_mapping)

            # Validate required columns
            required_cols = ["DATE", "MERCHANT", "MERCHANDISE_AMT", "CAT_DESCR"]
            missing = [col for col in required_cols if col not in df.columns]
            if missing:
                return (
                    html.Div(
                        html.P(
                            f"Missing required columns: {', '.join(missing)}",
                            className="error-text",
                        )
                    ),
                    "recommendations",
                )
        except Exception as e:
            return (
                html.Div(
                    html.P("Error parsing file: " + str(e), className="error-text")
                ),
                "recommendations",
            )

        try:
            # Run optimization with default CardData.csv
            res = run_optimization(
                txn_df=df,
                entity_level="ALL",  # Treat all transactions as one user
            )

            # Format results nicely with the requested structure
            details = res.get("details", {})
            summary = details.get("summary", {})

            # Single-line summary with spaced columns (approx. 3 tabs via margin)
            summary_row = html.P(
                [
                    html.Span(
                        [
                            html.Strong("Net Value: "),
                            f"${summary.get('net_value_$', 0):,.2f}",
                        ],
                        style={"display": "inline-block", "marginRight": "3rem"},
                    ),
                    html.Span(
                        [
                            html.Strong("Gross Rewards: "),
                            f"${summary.get('gross_rewards_$', 0):,.2f}",
                        ],
                        style={"display": "inline-block", "marginRight": "3rem"},
                    ),
                    html.Span(
                        [
                            html.Strong("Annual Fees: "),
                            f"${summary.get('total_fees_$', 0):,.2f}",
                        ],
                        style={"display": "inline-block", "marginRight": "3rem"},
                    ),
                    html.Span(
                        [
                            html.Strong("Effective Cashback: "),
                            f"{summary.get('effective_cashback_pct', 0):.2f}%",
                        ],
                        style={"display": "inline-block"},
                    ),
                ],
                className="summary-box",
            )

            # Build formatted children to match requested output exactly
            # Determine primary card (fallbacks if different naming present)
            cards_list = details.get("cards", [])
            primary = (
                details.get("primary_card")
                or details.get("primary")
                or res.get("y")
                or (cards_list[0]["card"] if cards_list else None)
            )

            # Recommended cards section: Primary + enumerated cards
            recommended_children = []
            primary_card_label = [
                html.Span(
                    f"{primary} (Annual Fee: ${next((c.get('fee', 0) for c in cards_list if c.get('card') == primary), 0):,.2f})"
                ),
            ]
            primary_card_img = (
                "assets/img/cards/" + get_card_image_file(primary) if primary else None
            )
            recommended_children.append(
                html.Div(
                    [
                        html.Img(
                            src=primary_card_img,
                            className="card-image",
                            alt=primary,
                        ),
                        html.Div(primary_card_label, className="card-label"),
                    ],
                    className="card-placeholder",
                )
            )
            # Avoid repeating the primary card in the enumerated list. Re-enumerate
            others = [c for c in cards_list if c.get("card") != primary]
            for i, card in enumerate(others):
                card_id = html.Strong(f"Card {i + 1}: ")
                card_label = html.Span(
                    f"{card.get('card', 'Unknown')} (Annual Fee: ${card.get('fee', 0):,.2f})"
                )
                card_img = "assets/img/cards/" + get_card_image_file(card.get("card"))
                recommended_children.append(
                    html.Div(
                        [
                            html.Img(
                                src=card_img,
                                className="card-image",
                                alt=card.get("card", "Unknown"),
                            ),
                            html.Div(
                                [
                                    card_label,
                                ],
                                className="card-label",
                            ),
                        ],
                        className="card-placeholder",
                    )
                )

            # Rewards single-line summary (with spacing)
            rewards_row = html.P(
                [
                    html.Span(
                        [
                            html.Strong("Net Value:"),
                            html.Span(f" ${summary.get('net_value_$', 0):,.2f}"),
                        ],
                        style={"display": "inline-block", "marginRight": "3rem"},
                    ),
                    html.Span(
                        [
                            html.Strong("Gross Rewards:"),
                            html.Span(f" ${summary.get('gross_rewards_$', 0):,.2f}"),
                        ],
                        style={"display": "inline-block", "marginRight": "3rem"},
                    ),
                    html.Span(
                        [
                            html.Strong("Annual Fees:"),
                            html.Span(f" ${summary.get('total_fees_$', 0):,.2f}"),
                        ],
                        style={"display": "inline-block", "marginRight": "3rem"},
                    ),
                    html.Span(
                        [
                            html.Strong("Effective Cashback:"),
                            html.Span(
                                f" {summary.get('effective_cashback_pct', 0):.2f}%"
                            ),
                        ],
                        style={"display": "inline-block"},
                    ),
                ],
                className="rewards-box",
            )

            # Category assignment lines
            categories_children = []
            for cat in sorted(
                details.get("by_category", []),
                key=lambda x: x.get("gross_return_$", 0),
                reverse=True,
            ):
                cat_name = cat.get("category", "")
                assigned = cat.get("assigned_card", "")
                multiplier = cat.get("multiplier", "")
                gross = cat.get("gross_return_$", 0)
                categories_children.append(
                    html.P(
                        [
                            html.Strong(f"{cat_name}:"),
                            html.Span(f" {assigned} "),
                            html.Span(
                                f"({multiplier}x, ${gross:,.2f} back)",
                                className="muted",
                            ),
                        ]
                    )
                )

            children = [
                html.H3("Optimization Summary"),
                html.P(
                    "Based on your spending habits, here are the recommended credit cards and their expected rewards."
                ),
                html.Div(recommended_children, className="top-cards"),
                html.Div(
                    [
                        html.H5("Rewards"),
                        html.P(
                            "Summary of expected rewards and fees based on the recommended cards."
                        ),
                        rewards_row,
                    ],
                    className="optimizer-result-box",
                ),
                html.Div(
                    [
                        html.H5("Category Assignment"),
                        html.P(
                            "How your spending categories are assigned to the recommended cards. For each category, a card is chosen to maximize rewards. The expected gross return is shown."
                        ),
                        html.Div(categories_children),
                    ],
                    className="optimizer-result-box",
                ),
            ]
        except Exception as e:
            return (
                html.Div(
                    html.P(
                        "Error running optimization: " + str(e), className="error-text"
                    )
                ),
                "recommendations",
            )

        # Return results and switch to recommendations tab
        return children, "recommendations"


layout()
