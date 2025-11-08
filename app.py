# Entry for the app
import dash
from dash import Dash, Input, Output, State, dcc, html
import dash_bootstrap_components as dbc

from callbacks import register_callbacks

from layout import app_layout
from layout import NAVBAR

app = dash.Dash(
    __name__,
    title= "Credit Card Points Optimizer",
    external_stylesheets=[dbc.themes.SANDSTONE, dbc.icons.BOOTSTRAP], 
    use_pages=True, 
    suppress_callback_exceptions=True
    )

server = app.server

# app.layout = build_layout(app)
app.layout = app_layout

# # Register callbacks (this function imports page modules and registers their callbacks)
register_callbacks(app)

# links pages to sidebar
@app.callback(Output("sidebar-nav", "children"), Input("url", "pathname"))
def update_navbar(url):
    return [
        html.Div(
            [
                html.H5(navbar_group),
                html.Hr(),
                html.Div(
                    [ 
                        dcc.Link(
                            html.Div(
                                [html.I(className=page_values["icon"] + " mr-1"), page_name],
                                className="d-flex align-items-center",
                            ),
                            href=page_values["relative_path"],
                            className="nav-link active mb-1"
                            if page_values["relative_path"] == url
                            else "nav-link mb-1",
                        )
                        for page_name, page_values in navbar_pages.items()
                    ]
                ),
            ],
            className="mb-4",
        )
        for navbar_group, navbar_pages in NAVBAR.items()
    ]


if __name__ == "__main__":
    app.run(port=8050, debug=True)