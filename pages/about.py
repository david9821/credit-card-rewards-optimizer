# Page 5: About page detialing team members

import dash
from dash import html

TITLE = "Credit Card Points Optimizer"
PAGE_TITLE = "About"

dash.register_page(
    __name__,
    name=PAGE_TITLE,
    title=f"{PAGE_TITLE} | {TITLE}",
)

layout = [
    html.H3("About"),
    html.P(
        [
            "This application was created for the Data and Visual Analytics course: CSE 6242, part of Georgia Tech's Online Master of Science in Analytics program.",
        ]
    ),
    html.H5("Authors"),
    html.Ul(
        [
            html.Li("Ankur Asthana"),
            html.Li("Christopher Marin"),
            html.Li("Christopher Friedman"),
            html.Li("David Hurick"),
            html.Li("Janine Mis"),
            html.Li("Vinicius Alves Hanada"),
        ]
    ),
    html.H5("Sources"),
    html.Ul(
        [
            html.Li(
                [
                    html.B("Data: "),
                    "Credit Card Spend by Merchant via ",
                    html.A(
                        "Delaware Open Data Portal",
                        href="https://data.delaware.gov/Government-and-Finance/Credit-Card-Spend-by-Merchant/8pzf-ge27",
                        target="_blank",
                        style={"color": "#64CCC9"},
                    ),
                ],
            ),
        ]
    ),
    html.Br(),
    html.P(["CSE 6242 | Fall 2025"]),
]
