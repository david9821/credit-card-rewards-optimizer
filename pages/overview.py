import dash
from dash import dcc, html
from layout import cards_pic

TITLE = "Credit Card Points Optimizer"
PAGE_TITLE = "Overview"

dash.register_page(
    __name__,
    name=PAGE_TITLE,
    title=f"{PAGE_TITLE} | {TITLE}",
    path="/",
    order=0,
)

overview_text = """
            This is the Credit Card Points Optimizer, a tool to help you choose
            the best credit card based on your spending habits. The tool
            analyzes your spending patterns and recommends credit cards that
            offer the most points based on your specific needs. This project
            is a final project for the [Data and Visual Analytics](https://poloclub.github.io/#cse6242)
            course at Georgia Tech.
            
            To get started, navigate to the [Optimizer](./optimizer) page to
            upload your credit card spending data and receive personalized
            credit card recommendations. If you'd like to view and explore the
            data used to train the recommendation model, head over to the
            [Data Explorer](./explorer) page. If you want to see all of the
            cards that could be recommended, check out the [Credit Cards](./creditcards)
            page.
            
            If you want to look at how this app is run or deploy it yourself,
            check out the [GitHub repository](https://github.gatech.edu/aasthana41/CreditCardOptimizer).
            """

layout = [
    html.H3("Overview"),
    html.P(
        [
            dcc.Markdown(overview_text, link_target="_blank"),
        ]
    ),
    html.Br(),
    html.Img(src=cards_pic, width = 800, 
            #  className='center-image'
             className="w-100",
             title = "source: CNN Underscored"
             ),
    html.P("  source: CNN Underscored", style={'fontSize': '8px'})
]
