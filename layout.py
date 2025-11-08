# This code has the high level layout for the app and sidebar layout.

import dash
from dash import dcc, html
import dash_bootstrap_components as dbc

# logo for top of sidebar
GATECH_LOGO = "assets/img/GeorgiaTech_RGB.png"

# sidebar links / sections
NAVBAR = {
    "Overview": {
        "Overview": {"icon": "bi bi-house", "relative_path": "/"},
        "Credit Cards": {"icon": "bi bi-credit-card-fill", "relative_path": "/creditcards"},
    },
    "Insights": {
        "Data Explorer": {"icon": "bi bi-stars", "relative_path": "/explorer"},
        "Optimizer": {"icon": "bi bi-award-fill", "relative_path": "/optimizer"},
    },
    "About": {
        "About": {"icon": "bi bi-info-circle", "relative_path": "/about"},
    },
}

# generate links for each part of sidebar
def generate_nav_links(navbar_dict):
    nav_items = []
    for category, items in navbar_dict.items():
        # Add a category header
        nav_items.append(html.Div(category, className="navbar-category"))
        # Add links for each item in the category
        for label, details in items.items():
            nav_items.append(
                dbc.NavLink(
                    [html.I(className=details["icon"], style={"margin-right": "0.5rem"}),
                     label,
                    ],
                    href=details["relative_path"],
                    className="nav-link",
                )
            )
    return nav_items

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
    style={'fontSize': 24, 
        #    'font-weight': 'bold'
          }, 
           className="lead"),
    html.P(" ", style={'fontSize': 22}),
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
    


# @app.callback(Output("sidebar-nav", "children"), Input("url", "pathname"))
# def update_navbar(url: str) -> list:
#     return [
#         html.Div(
#             [
#                 html.H5(navbar_group),
#                 html.Hr(),
#                 html.Div(
#                     [ 
#                         dcc.Link(
#                             html.Div(
#                                 [html.I(className=page_values["icon"] + " mr-1"), page_name],
#                                 className="d-flex align-items-center",
#                             ),
#                             href=page_values["relative_path"],
#                             className="nav-link active mb-1"
#                             if page_values["relative_path"] == url
#                             else "nav-link mb-1",
#                         )
#                         for page_name, page_values in navbar_pages.items()
#                     ]
#                 ),
#             ],
#             className="mb-4",
#         )
#         for navbar_group, navbar_pages in NAVBAR.items()
#     ]