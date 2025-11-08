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
