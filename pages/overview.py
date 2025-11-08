import dash
from dash import html

TITLE = "Credit Card Points Optimizer"
PAGE_TITLE = "Overview"

dash.register_page(
    __name__,
    name=PAGE_TITLE,
    title=f"{PAGE_TITLE} | {TITLE}",
    path="/",
    order=0,
)

layout = [
    html.H3("Overview"),
    html.P(["Overview text goes here."
            ,]
    ),
]