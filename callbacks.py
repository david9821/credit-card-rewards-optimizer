# This is the main callback registration and routing module.
# Here we register the page routing callback. Essentially all the pages that have some interactivity
# are included here through the register_callbacks function.


def register_callbacks(app):
    # to avoid circular imports at module import time.
    from pages import creditcards, explorer, optimizer

    creditcards.register_callbacks(app)
    explorer.register_callbacks(app)
    optimizer.register_callbacks(app)
