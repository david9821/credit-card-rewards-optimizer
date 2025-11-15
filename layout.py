# This code has the high level layout for the app and sidebar layout.

import dash
from dash import dcc, html
import dash_bootstrap_components as dbc

# logo for top of sidebar
GATECH_LOGO = "assets/img/GeorgiaTech_RGB.png"

# cards image for overview page
cards_pic = "assets/img/cards.jpg"

# colors for graphs
gt_colors = [
    "#003057",  # Navy
    "#B3A369",  # Gold
    "#EAAA00",  # Mustard
    "#A4D233",  # Lime
    "#3A5DAE",  # Blue
    "#54585A",  # Grey
    "#64CCC9",  # Light Teal
    "#377117",  # Green
    "#E04F39",  # Red
    "#5F249F",  # Purple
    "#008C96",  # Teal
]

# sidebar links / sections
NAVBAR = {
    "": {
        "Overview": {"icon": "bi bi-house", "relative_path": "/"},
        "Optimizer": {"icon": "bi bi-award-fill", "relative_path": "/optimizer"},
        "Data Explorer": {"icon": "bi bi-stars", "relative_path": "/explorer"},
    },
    # "Insights": {
    # },
    "Info": {
        "Credit Cards": {"icon": "bi bi-credit-card-fill", "relative_path": "/creditcards"},
        "About": {"icon": "bi bi-info-circle", "relative_path": "/about"},
    },
}

# sidebar style
SIDEBAR_STYLE = {
    "position": "fixed",
    "top": 0,
    "left": 0,
    "bottom": 0,
    "width": "16rem",
    "padding": "2rem 1rem",
    "background-color": "#f8f9fa",
}

# greate sidebar
sidebar = html.Div([
    html.Img(src=GATECH_LOGO, width=150),
    html.Hr(),
    html.P("Credit Card Points Optimizer",
    style={'fontSize': 26, 
        #    'font-weight': 'semibold'
          }, 
           className="lead"),
    # html.P(" ", style={'fontSize': 22}),
    dbc.Nav([], vertical=True, pills=True, id="sidebar-nav"),
    ],
    style=SIDEBAR_STYLE,
    className="d-none d-md-block",  # hidden on small screens
    id="sidebar",
)

# content style for pages
CONTENT_STYLE = {
    "margin-left": "18rem",
    "margin-right": "2rem",
    "padding": "2rem 1rem",
}

# content
content = html.Div(
    dbc.Spinner(
        dash.page_container,
        delay_show=0,
        delay_hide=100,
        color="primary",
        spinner_class_name="fixed-top",
        spinner_style={"margin-top": "100px"},
    ),
    style=CONTENT_STYLE,
    className="content",
)


# cobine layout features from above into app layout
app_layout = html.Div([dcc.Location(id="url"), 
                    sidebar, 
                    content])
