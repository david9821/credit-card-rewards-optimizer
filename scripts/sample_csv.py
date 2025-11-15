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
