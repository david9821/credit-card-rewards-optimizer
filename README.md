# Credit Card Optimizer & Visualizer (Dash)

A modular Dash web application for analyzing credit card transactions and optimizing card selection for maximum rewards. The app loads real transaction data, runs optimization using PuLP, and displays interactive charts with dynamic filtering.

## Features

- **Page 1 (Delaware State Employee Transactions)**: Loads the full `delaware_sample.csv` dataset on demand, displays top 3 recommended cards by gross return, and provides interactive charts:
  - Spending by category (bar chart with year filter, top 8 categories + "Other")
  - Category share (pie chart with year filter, top 8 + "Other")
  - Top 10 departments by spend (bar chart with year filter)
  - Spending over time (line chart, monthly totals over the last 2 years)
- **Page 2 (Credit Card Optimizer)**: Upload your own transaction CSV, view line and pie charts with dropdowns (year/month/quarter, category/weekday), and run optimization to see recommended cards and category assignments.

- **Page 3 (Credit Cards)**: Browse all credit cards from `CardData.csv` in a filterable table with:

- **Page 3 (Credit Cards)**: Browse all credit cards (loaded via `utils.load_carddata()`) in a filterable table with:

  - Issuer filter (multi-select)
  - Annual fee filter (radio: All / Zero Fee / Non-Zero Fee)
  - Sort by card name, issuer, annual fee, or point value
  - Columns: Card Name, Issuer, Annual Fee, Point Value, Rewards Summary

- **Page 4 (Team)**: Team information page.

## Getting Started

```bash
# Create a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

Open http://127.0.0.1:8050 in your browser.

## Project Structure

- `app.py` – Entry point; sets up the Dash app
- `layout.py` – Sidebar and main layout
- `callbacks.py` – Page routing and callback registration
- `pages/` – Modular pages (page1.py, page2.py, page3.py, page4.py)
- `optimize_main.py` – Core optimization logic using PuLP (runs on entire dataset)
- `optimize_usr.py` – Optimization wrapper for user-uploaded data
- `utils.py` – Helper functions (CSV parsing)
- `assets/style.css` – Custom CSS styling
- `data/` – CSV files:
  - `delaware_sample.csv` – Full transaction dataset
  - `CardData.csv` – Credit card info (multipliers, fees, categories). The application loads the canonical card dataset via the helper `utils.load_carddata()`; pages should use that loader rather than directly reading a hard-coded file path.
  - `sample_txns_*.csv` – Sample transaction files for testing

## How to Extend

- **Add a new page**: Create `pages/pageX.py` with `layout()` and `register_callbacks(app)` functions, then import and register it in `callbacks.py`.
- **Modify sidebar**: Edit `layout.py` to add/remove links.
- **Update styles**: Customize `assets/style.css`.
- **Change optimization logic**: Edit `optimize_main.py` or `optimize_usr.py`.
- **Adjust chart limits**: Modify the `n=8` parameter in `_top_n_with_other()` calls in `pages/page1.py` to show more/fewer categories.

## Data Requirements

### Transaction CSV (for Page 2 upload)

Expected columns (case-insensitive, will be normalized):

- `date` or `DATE` – Transaction date
- `merchant` or `MERCHANT` – Merchant name
- `amount` or `MERCHANDISE_AMT` – Transaction amount
- `category` or `CAT_DESCR` – Spending category

### Card data (CSV schema)

The canonical card dataset is provided as a CSV in `data/` and is loaded by the application via `utils.load_carddata()`. When developing or testing you can still inspect or replace `data/CardData.csv`, but avoid directly coupling pages or modules to a hard-coded file path.

Expected columns (CSV schema):

- `card_name` – Card name
- `issuer` – Issuing bank
- `annual_fee` – Annual fee ($)
- `category` – Spending category
- `multiplier` – Rewards multiplier (e.g., 3x, 5x)
- `point_value` – Point value in dollars per point (e.g., 0.01)

## Notes

- All animations and UI interactions are CSS-based; no custom JavaScript is used.
- Charts are constrained to prevent overflow (top-N aggregation, monthly resampling for time series, fixed heights).
- The optimizer uses PuLP (CBC solver) to maximize net rewards (gross rewards - annual fees) subject to a maximum of 3 cards.
