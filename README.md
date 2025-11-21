# Credit Card Optimizer

This is our team project for the class CSE6242. We have built an interactive web application using dash for analyzing credit card transactions. We have created an optimizing engine using PuLP to make card selection by maximizing rewards. The app loads real transaction data made available by State of Delaware, runs our optimization engine and displays interactive charts.

Watch the Demo video [here](https://youtu.be/t3mIhm6bn9Q).

## Prerequisites

- **Python 3.12 or higher** (required)
- **Git** (for cloning the repository)
- **Docker** (optional, for containerized deployment)

Check Python version:

```bash
python3 --version
```

## Installation & Setup

### 1. Clone or Download the Repository

```bash
# Clone with Git
git clone https://github.gatech.edu/aasthana41/CreditCardOptimizer.git

cd CreditCardOptimizer
```

### 2. Data Retrieval

After cloning the repository, in your web browser, navigate to the Delaware
Credit Card Spend Dataset [here](https://data.delaware.gov/Government-and-Finance/Credit-Card-Spend-by-Merchant/8pzf-ge27).
At the top right of the page, click on the `export` button. In the pop-up that
appears, make sure `Download File` is selected, and the export format is `CSV`.
To quickly download a subset of the data, you can select `Modified data` or if
you want to see the application run using the full dataset, select `All data`.
Click on the `Download` button. Once the data is downloaded, move it to the
`data` directory inside of this repository and name the data file
`delaware_sample.csv`.

### 3. Install and Run the Application

#### Option A: Run with uv (Recommended)

```bash
# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create virtual environment
uv venv

#Activate it
source .venv/bin/activate

#and install dependencies
uv pip install -r requirements.txt
```

#### Option B: Run with Python venv

```bash
# Create a virtual environment
python -m venv .venv

# Activate the virtual environment
# On macOS/Linux:
source .venv/bin/activate
# On Windows:
# .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

#### Option E: Run with Docker

The application includes a multi-stage Dockerfile for production deployment.

```bash
# Build the Docker image
docker build -t creditcard-optimizer .

# Run the container
docker run -p 8050:8050 creditcard-optimizer
```

### Accessing the Application

Once the application is running, open your web browser and navigate to:

**<http://localhost:8050>**

The app will be accessible on port **8050** by default.

## Key Files

- [`app.py`](./app.py) – Main entry point; initializes the Dash app with Bootstrap theme
- [`optimize_usr.py`](./optimize_usr.py) – Runs PuLP optimization to select top 3 credit cards
- files in [`pages`](./pages/) - pages of the web application
- `data/CardData.csv` – Canonical credit card dataset
- `data/cat_map.json` – Maps transaction categories to standard spending categories

## Contributing

### Adding or changing pages

- **Add a new page**: Create `pages/page_name.py` with `layout()` function and `register_callbacks(app)` function, then import and register it in `callbacks.py`.
- **Modify sidebar**: Edit `layout.py` and update the `NAVBAR` dictionary to add/remove links.
- **Update styles**: Customize `assets/style.css` for visual styling.
- **Change optimization logic**: Edit `optimize_usr.py` to modify PuLP constraints or objective function.
- **Adjust chart limits**: Modify aggregation parameters in page modules to show more/fewer categories.

## Data Requirements

### Transaction CSV (for Optimizer page upload)

Expected columns (case-insensitive, will be normalized by `utils.detect_columns()`):

- `date` or `DATE` or `post_date` or `txn_date` – Transaction date
- `merchant` or `MERCHANT` – Merchant name (optional)
- `amount` or `MERCHANDISE_AMT` or `amt` – Transaction amount
- `category` or `CAT_DESCR` or `model_cat` – Spending category
- `fiscal_year` or `year` – Fiscal year (optional, will be derived from date if missing)
- `fiscal_qtr` or `quarter` – Fiscal quarter (optional)
- `fiscal_period` or `month` – Fiscal period/month (optional)

**Sample transaction CSVs** are provided in `data/sample_txns_*.csv` for testing.

### Card Data CSV (CardData.csv)

The canonical card dataset is provided as `data/CardData.csv` and is loaded by the application via `utils.load_carddata()`. When developing or testing you can inspect or replace this file, but avoid directly coupling pages or modules to a hard-coded file path.

Expected columns:

- `card_name` – Card name
- `issuer` – Issuing bank
- `annual_fee` – Annual fee in dollars
- `category` – Spending category (e.g., dining, travel, groceries)
- `multiplier` – Rewards multiplier (e.g., 3x, 5x)
- `point_value` – Point value in dollars per point (e.g., 0.01 = 1¢ per point)

### Category Mapping (cat_map.json)

The `data/cat_map.json` file maps raw transaction categories to standardized spending categories used by the optimizer. Edit this file to customize category mapping for your transaction data.

## Development

### Running in Debug Mode

The app runs in debug mode by default (see [`app.py`](./app.py)):

```python
app.run(port=8050, debug=True)
```

For production, set `debug=False`.

## Production Deployment

For production deployment, use docker

```bash
docker run -p 8050:8050 creditcard-optimizer
```
