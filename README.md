# Credit Card Optimizer

This is our team project for the class CSE6242. We have built an interactive web application using dash for analyzing credit card transactions. We have created an optimizing engine using PuLP to make card selection by maximizing rewards. The app loads real transaction data made available by State of Delaware, runs our optimization engine and displays interactive charts. 

## Features

- **Overview**: To give an overall description of the project.
- **Credit Cards**: To show all the credit cards that have been used by the optimization engine.
- **Data Explorer**: To analyze Delaware transaction data with interactive visualizations and display top three credit cards that would have given maximum rewards on these transactions. Some other charts include:
  - Spending by category 
  - Category share 
  - Top departments by spend 
  - Spending over time 
- **Optimizer**: Users can upload their transaction CSV and run optimization to see recommended cards and category assignments. They can also interactively visualize their transactions using line and pie charts.
- **About**: Team information page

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

# Or download and extract the ZIP file, then navigate to the folder
cd CreditCardOptimizer
```

### 2. Choose Your Installation Method

## Option A: Run Directly without virtual environment

**Not recommended** – Because it may cause conflicts with system Python packages.

```bash
# Install dependencies globally
pip3 install -r requirements.txt

# Run the app
python3 app.py
```

Then open your browser to **http://127.0.0.1:8050**

---

## Option B: Run with Python venv (Recommended)

```bash
# Create a virtual environment
python3 -m venv .venv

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

Open your browser to **http://127.0.0.1:8050**

To deactivate the virtual environment when done:

```bash
deactivate
```

---

## Option C: Run with Micromamba

[Micromamba](https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html) is a fast, lightweight package manager compatible with Conda.

```bash
# Install micromamba if not already installed
# See: https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html

# Create a new environment with Python 3.12
micromamba create -n creditcard python=3.12 -c conda-forge

# Activate the environment
micromamba activate creditcard

# Install dependencies using pip
pip install -r requirements.txt

# Run the app
python app.py
```

Open your browser to **http://127.0.0.1:8050**

To deactivate:

```bash
micromamba deactivate
```

To remove the environment:

```bash
micromamba env remove -n creditcard
```

---

## Option D: Run with uv 

```bash
# Install uv if not already installed
# macOS/Linux:
curl -LsSf https://astral.sh/uv/install.sh | sh
# Or with pip:
# pip install uv

# Create a virtual environment
uv venv

# Activate the virtual environment
# On macOS/Linux:
source .venv/bin/activate
# On Windows:
# .venv\Scripts\activate

# Install dependencies from pyproject.toml
uv pip install -r requirements.txt
# Or sync directly from pyproject.toml:
# uv pip sync requirements.txt

# Run the app
python app.py
```

Open your browser to **http://127.0.0.1:8050**

---

## Option E: Run with Docker

The application includes a multi-stage Dockerfile for production deployment.

```bash
# Build the Docker image
docker build -t creditcard-optimizer .

# Run the container
docker run -p 8050:8050 creditcard-optimizer
```

Open your browser to **http://127.0.0.1:8050**

**Optional flags:**

```bash
# Run in detached mode (background)
docker run -d -p 8050:8050 --name creditcard-app creditcard-optimizer

# View logs
docker logs creditcard-app

# Stop the container
docker stop creditcard-app

# Remove the container
docker rm creditcard-app
```

---

## Accessing the Application

Once the application is running, open your web browser and navigate to:

**http://127.0.0.1:8050** or **http://localhost:8050**

The app will be accessible on port **8050** by default.

## Project Structure

```
CreditCardOptimizer/
├── app.py                    # Entry point; sets up the Dash app and server
├── layout.py                 # Sidebar and main layout definition
├── callbacks.py              # Page routing and callback registration
├── utils.py                  # Helper functions (CSV parsing, data loading)
├── optimize_usr.py           # Optimization wrapper for user-uploaded data
├── main.py                   # Alternative entry point (optional)
├── requirements.txt          # Python dependencies (generated from pyproject.toml)
├── pyproject.toml            # Project metadata and dependencies
├── Dockerfile                # Multi-stage Docker build configuration
├── README.md                 # This file
├── pages/                    # Modular page components
│   ├── __init__.py
│   ├── overview.py           # Overview/home page
│   ├── creditcards.py        # Credit card browser
│   ├── explorer.py           # Data explorer with visualizations
│   ├── optimizer.py          # Transaction upload and optimization
│   └── about.py              # Team information
├── assets/                   # Static assets
│   ├── style.css             # Custom CSS styling
│   └── img/                  # Images (logos, etc.)
├── data/                     # Data files
│   ├── CardData.csv          # Credit card info (multipliers, fees, categories)
│   ├── cat_map.json          # Category mapping for transaction classification
│   ├── sample_txns_1.csv     # Sample transaction files for testing
│   ├── sample_txns_2.csv
│   ├── sample_txns_3.csv
│   └── sample_txns_4.csv
└── __pycache__/              # Python cache (generated)
```

**Key Files:**

- `app.py` – Main entry point; initializes the Dash app with Bootstrap theme
- `utils.py` – Contains `load_carddata()`, `parse_contents()`, and other data utilities
- `optimize_usr.py` – Runs PuLP optimization to select top 3 credit cards
- `data/CardData.csv` – Canonical credit card dataset (loaded via `utils.load_carddata()`)
- `data/cat_map.json` – Maps transaction categories to standard spending categories

## How to Extend

- **Add a new page**: Create `pages/pageX.py` with `layout()` function and `register_callbacks(app)` function, then import and register it in `callbacks.py`.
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

## Troubleshooting

### Port Already in Use

If port 8050 is already in use, you can change the port in `app.py`:

```python
app.run(port=8051, debug=True)  # Change 8050 to another port
```

### Missing Dependencies

If you encounter import errors, ensure all dependencies are installed:

```bash
pip install -r requirements.txt
```


## Development

### Running in Debug Mode

The app runs in debug mode by default (see `app.py`):

```python
app.run(port=8050, debug=True)
```

Debug mode enables:

- Hot reloading (automatic refresh on code changes)
- Detailed error messages in the browser
- Interactive debugger

For production, set `debug=False` or use Gunicorn:

```bash
gunicorn app:server --bind 0.0.0.0:8050
```

### Updating Dependencies

If you modify `pyproject.toml`, regenerate `requirements.txt`:

```bash
# With uv:
uv pip compile pyproject.toml -o requirements.txt

# Or manually update requirements.txt and install:
pip install -r requirements.txt
```

## Production Deployment

For production deployment, use Gunicorn (already included in dependencies):

```bash
# Run with Gunicorn (4 workers)
gunicorn app:server --bind 0.0.0.0:8050 --workers 4

# Or use the Docker image (recommended)
docker run -p 8050:8050 creditcard-optimizer
```

The Docker image uses Gunicorn by default (see `Dockerfile`).

## Important Notes

- **No Environment Variables Required**: The application works out of the box with no configuration needed
- **CSS-Based UI**: All animations and UI interactions are CSS-based; no custom JavaScript is used
- **Chart Optimization**: Charts are constrained to prevent overflow (top-N aggregation, monthly resampling for time series, fixed heights)
- **Optimizer Constraints**: The optimizer uses PuLP (CBC solver) to maximize net rewards (gross rewards - annual fees) subject to a maximum of 3 cards
- **Data Files Included**: Sample transaction data and credit card information are included in the `data/` directory
- **Bootstrap Theme**: The app uses the SANDSTONE Bootstrap theme from Dash Bootstrap Components

## Technologies Used

- **[Dash](https://dash.plotly.com/)** – Web framework for interactive Python apps
- **[Plotly](https://plotly.com/python/)** – Interactive charting library
- **[Dash Bootstrap Components](https://dash-bootstrap-components.opensource.faculty.ai/)** – Bootstrap styling for Dash
- **[PuLP](https://coin-or.github.io/pulp/)** – Linear programming optimization library
- **[Pandas](https://pandas.pydata.org/)** – Data manipulation and analysis
- **[Gunicorn](https://gunicorn.org/)** – WSGI HTTP server for production
- **[Docker](https://www.docker.com/)** – Containerization platform

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Commit your changes (`git commit -am 'Add new feature'`)
4. Push to the branch (`git push origin feature/your-feature`)
5. Create a Pull Request


