# Credit Card Optimizer

This project originated as a graduate-level team project for Georgia Tech’s CSE 6242 (Data & Visual Analytics) and has since been repurposed and maintained as a personal portfolio project.

It is an interactive web application built with Dash that analyzes credit card transaction data and recommends optimal credit card selections by maximizing rewards. The core engine is a mixed-integer linear program (MILP) implemented in Python using PuLP.

The application operates on a large, real, publicly available dataset of approximately 1.7 million credit card transactions from the State of Delaware, and is also designed to consume user-uploaded transaction data to generate personalized recommendations. Results are presented through interactive charts and dashboards.

Watch the Demo video [here](https://youtu.be/t3mIhm6bn9Q).

## My Role & Contributions

I was responsible for the design and implementation of the core optimization engine that powers this project. This includes modeling reward structures and constraints, incorporating annual fees as fixed costs, building the data ingestion and category normalization pipeline, and producing the end-to-end workflow that outputs an optimal credit-card portfolio based on spending behavior.

While this project originated in a shared academic repository, the optimization logic, data modeling, and system design reflected here are my work. The commit history may not fully represent individual contributions due to centralized pushes under a different account during development. For clarity, the project description and recommendations on my LinkedIn profile accurately reflect my role in building the optimization engine and overall system.

This repository represents the maintained and portfolio-ready version of the project, focused on clarity, correctness, and real-world applicability.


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

#### Option C: Run with Docker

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

- `app.py` – Main entry point; initializes the Dash app
- `layout.py` – Sidebar navigation and app layout structure
- `callbacks.py` – Registers page callbacks
- `utilities.py` – Data loading, parsing, and chart preparation utilities
- `optimization_engine.py` – PuLP-based optimization to maximize credit card rewards
- `pages/explorer.py` – Delaware dataset analysis with interactive charts
- `pages/optimizer.py` – Upload transactions and get personalized recommendations
- `pages/creditcards.py` – Browse credit cards catalog
- `pages/about.py` – Project information

## Contributing

- **New page**: Create `pages/page_name.py` with `layout()` and `register_callbacks()`, register in `callbacks.py`
- **Navigation**: Edit `layout.py` NAVBAR
- **Styling**: Edit `assets/style.css`
- **Optimization**: Edit `optimization_engine.py`
- **Data**: Update `data/CardData.csv` or add samples to `data/`

## Data Requirements

### Transaction CSV (for Optimizer page upload)

Required columns (column names are case-insensitive and will be auto-detected):

- `DATE` – Transaction date
- `MERCHANT` – Merchant name
- `MERCHANDISE_AMT` – Transaction amount
- `CAT_DESCR` – Spending category (e.g., Dining, Gas, Groceries)

Sample transaction files are provided in `data/sample_txns_*.csv` for testing.

### Card Data CSV

The application uses `data/CardData.csv` which contains credit card information:

- `card_name` – Card name
- `issuer` – Issuing bank
- `annual_fee` – Annual fee in dollars
- `category` – Spending category
- `multiplier` – Rewards multiplier (e.g., 3x, 5x)
- `point_value` – Point value per point (e.g., 0.01 = 1¢)

You can edit this file to add new cards or update existing card data.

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
