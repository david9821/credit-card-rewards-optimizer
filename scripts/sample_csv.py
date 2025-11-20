# This script to creates a random sample (10%) of the original CSV data
# The resulting file is then in the app data folder as a smaller file so that it can be
# uploaded to githiub and used in the app without exceeding file size limits.
# There is no need to run this script again unless the original data file changes.

# This script is not used in the main app.

import csv
import random

from tqdm import tqdm

RAW_DATA = "data/State_Employee_Credit_Card_Transactions_20251115.csv"

SEED = 123456

with (
    open(RAW_DATA, "r", newline="", encoding="utf-8") as input_file,
    open("data/delaware_sample.csv", "w", newline="", encoding="utf-8") as output_file,
):
    reader = csv.reader(input_file)
    writer = csv.writer(output_file)

    header = next(reader)
    writer.writerow(header)

    random.seed(SEED)

    for row in tqdm(reader):
        if random.random() < 0.10:
            writer.writerow(row)
