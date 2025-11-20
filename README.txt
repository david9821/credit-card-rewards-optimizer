# Credit Card Points Optimizer

## Description

The Credit Card Points Optimizer is a web application using the dash framework,
designed to analyze credit card transactions to find the credit card(s) that
will best maximize the rewards able to be redeemed from those credit cards.

The `Data Explorer page shows summary data from different government departments
within the state of Delaware and the cards that could be best used to optimize
the rewards redeemed. The`Optimizer` page allows users to upload their own
transactions or see the transactions of some sample data and the cards that
best maximize the rewards able to be redeemed from those transactions.
Watch the Demo video [here](https://youtu.be/t3mIhm6bn9Q).

## Installation

### Prerequisites

- **Python 3.12 or higher** (required)
- **Docker** (optional, for containerized deployment)

You can check your Python version:

```bash
python3 --version
```

### {Optional} Download Full Data

If you would like to download the full dataset used to train our optimization
model, in your web browser, navigate to the Delaware
Credit Card Spend Dataset [here](https://data.delaware.gov/Government-and-Finance/Credit-Card-Spend-by-Merchant/8pzf-ge27).
At the top right of the page, click on the `export` button. In the pop-up that
appears, make sure `Download File` is selected, and the export format is `CSV`.
To quickly download a subset of the data, you can select `Modified data` or if
you want to see the application run using the full dataset, select `All data`.
Click on the `Download` button. Once the data is downloaded, move it to the
`data` directory inside of this repository and name the data file
`delaware_sample.csv`.

### Sample the full data

Included with this project is a script, `script/sample_csv.py`. This script
randomly samples the full dataset and was used to generate the toy sample data
packaged with this project. If you would like to run this sampling script,
after downloading the full dataset, change the value of `RAW_DATA` within this
script to point to the location of the downloaded dataset, then run the script.

### Install and Run the Application

We provide three options for running the application. Please use the option that
best suits your needs.

#### Using uv (Recommended)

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

#### Using python venv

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
```

#### Using Docker

```bash
# Build the Docker image
docker build -t creditcard-optimizer .
```

## Execution

Depending on what installation method you chose, use the corresponding method to
run the application. After running one of the below commands, open your web
browser and navigate to:

**<http://localhost:8050>**

The app will be accessible on port **8050** by default.

### Run using uv

```bash
uv run app.py
```

### Run using python venv

```bash
python app.py
```

### Run using docker

```bash
docker run -p 8050:8050 creditcard-optimizer
```

### Navigation

Once the app is running, you will start at the `Overview` page. You can then
navigate to the `Credit Cards` page to view all of the credit cards that could
be recommended. On the `Data Explorer`, click the `Explore Data` page to view
analysis of the data used to train the optimizer. On the `Optimizer` page, you
can select a sample dataset, then click on `Load Sample` to view summary data
about those transactions. Then click the `Optimize` button to see the
recommended credit cards.

If you'd like to upload your own credit card transactions, you can also upload
that file on this page. Minimally, that file needs the following columns:

- `date` or `DATE` or `post_date` or `txn_date` – Transaction date
- `merchant` or `MERCHANT` – Merchant name
- `amount` or `MERCHANDISE_AMT` or `amt` – Transaction amount
- `category` or `CAT_DESCR` or `model_cat` – Spending category
- `fiscal_year` or `year` – Fiscal year (optional, will be derived from date if missing)
- `fiscal_qtr` or `quarter` – Fiscal quarter (optional)
- `fiscal_period` or `month` – Fiscal period/month (optional)

Before uploading your transactions, make sure to remove your payments on the credit
card and to make sure that your charges are positive numbers.

## Demo Video

You can access our demo video here:
