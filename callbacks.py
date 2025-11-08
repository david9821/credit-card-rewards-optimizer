# Main callback registration and routing module.
# Here we register the page routing callback and then call each page's
# register_callbacks to attach page-specific callbacks.

def register_callbacks(app):
    # Importing here to avoid circular imports at module import time.
    from pages import overview, creditcards,explorer, optimizer, about

    creditcards.register_callbacks(app)
    explorer.register_callbacks(app)
    optimizer.register_callbacks(app)
    # about.register_callbacks(app)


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