"""Generate a reproducible, intentionally messy 10,000-row retail dataset.

Real-world data is dirty, so this script injects duplicates, missing values,
inconsistent casing and stray whitespace. The ETL step then has real work to do.
If you have your own dataset (e.g. from Kaggle), skip this script and put your
CSV at data/raw/retail_sales_raw.csv with the same column names.
"""
import numpy as np
import pandas as pd

from config import RAW_CSV

SEED = 42
N_ROWS = 10_000
rng = np.random.default_rng(SEED)

LOCATIONS = [  # city, state, region
    ("Pune", "Maharashtra", "West"), ("Mumbai", "Maharashtra", "West"),
    ("Nagpur", "Maharashtra", "West"), ("Ahmedabad", "Gujarat", "West"),
    ("Delhi", "Delhi", "North"), ("Jaipur", "Rajasthan", "North"),
    ("Lucknow", "Uttar Pradesh", "North"), ("Chandigarh", "Chandigarh", "North"),
    ("Bengaluru", "Karnataka", "South"), ("Chennai", "Tamil Nadu", "South"),
    ("Hyderabad", "Telangana", "South"), ("Kochi", "Kerala", "South"),
    ("Kolkata", "West Bengal", "East"), ("Bhubaneswar", "Odisha", "East"),
    ("Patna", "Bihar", "East"), ("Guwahati", "Assam", "East"),
]

PRODUCTS = [  # name, category, sub_category, base price
    ("Laptop 14-inch", "Electronics", "Computers", 55000), ("Wireless Mouse", "Electronics", "Accessories", 799),
    ("Bluetooth Headphones", "Electronics", "Audio", 2999), ("Smartphone X", "Electronics", "Mobiles", 24999),
    ("USB-C Charger", "Electronics", "Accessories", 1299), ("Smart Watch", "Electronics", "Wearables", 6999),
    ("Office Chair", "Furniture", "Seating", 7499), ("Study Table", "Furniture", "Tables", 5499),
    ("Bookshelf", "Furniture", "Storage", 4299), ("LED Desk Lamp", "Furniture", "Lighting", 1199),
    ("Cotton T-Shirt", "Clothing", "Men", 599), ("Denim Jeans", "Clothing", "Men", 1599),
    ("Kurti", "Clothing", "Women", 1099), ("Running Shoes", "Clothing", "Footwear", 2999),
    ("Notebook Pack (5)", "Stationery", "Paper", 349), ("Gel Pen Box", "Stationery", "Writing", 199),
    ("Backpack", "Accessories", "Bags", 1499), ("Water Bottle", "Accessories", "Kitchen", 449),
    ("Mixer Grinder", "Home Appliances", "Kitchen", 3499), ("Air Fryer", "Home Appliances", "Kitchen", 6499),
]

FIRST = ["Aarav", "Vivaan", "Aditya", "Ishaan", "Rohan", "Karan", "Neha", "Priya", "Anjali", "Sneha",
         "Pooja", "Riya", "Kavya", "Meera", "Sanjay", "Amit", "Rahul", "Nikhil", "Divya", "Tanvi"]
LAST = ["Sharma", "Patil", "Deshmukh", "Kulkarni", "Joshi", "Gupta", "Singh", "Reddy", "Iyer", "Nair",
        "Mehta", "Shah", "Khan", "Das", "Banerjee", "Verma", "Yadav", "Pawar", "More", "Jadhav"]


def build_customers(n=1500):
    ids = [f"C{1000 + i}" for i in range(n)]
    names = [f"{rng.choice(FIRST)} {rng.choice(LAST)}" for _ in range(n)]
    return pd.DataFrame({
        "customer_id": ids,
        "customer_name": names,
        "gender": rng.choice(["Male", "Female"], n),
        "age": rng.integers(18, 70, n),
        "email": [f"{nm.lower().replace(' ', '.')}{i}@example.com" for i, nm in enumerate(names)],
    })


def main():
    customers = build_customers()
    # a few customers buy far more often -> makes the "above-average customer" query meaningful
    weights = rng.pareto(2.0, len(customers)) + 1
    weights /= weights.sum()
    cust_idx = rng.choice(len(customers), N_ROWS, p=weights)
    prod_idx = rng.integers(0, len(PRODUCTS), N_ROWS)
    loc_idx = rng.integers(0, len(LOCATIONS), N_ROWS)

    # seasonal order dates over 2 years (Oct-Dec busier)
    all_days = pd.date_range("2023-01-01", "2024-12-31")
    season = np.where(all_days.month.isin([10, 11, 12]), 2.0, 1.0)
    dates = rng.choice(all_days, N_ROWS, p=season / season.sum())

    df = pd.DataFrame({
        "order_id": [f"ORD{100000 + i}" for i in range(N_ROWS)],
        "order_date": pd.to_datetime(dates).strftime("%Y-%m-%d"),
    })
    df = pd.concat([df, customers.iloc[cust_idx].reset_index(drop=True)], axis=1)
    loc = pd.DataFrame(LOCATIONS, columns=["city", "state", "region"]).iloc[loc_idx].reset_index(drop=True)
    prod = pd.DataFrame(PRODUCTS, columns=["product_name", "category", "sub_category", "unit_price"])
    prod.insert(0, "product_id", [f"P{200 + i}" for i in range(len(prod))])
    prod = prod.iloc[prod_idx].reset_index(drop=True)
    df = pd.concat([df, loc, prod], axis=1)
    df["unit_price"] = (df["unit_price"] * rng.uniform(0.95, 1.05, N_ROWS)).round(2)
    df["quantity"] = rng.integers(1, 6, N_ROWS)
    df["discount"] = rng.choice([0, 0, 0, 5, 10, 15, 20], N_ROWS)  # percent
    df["payment_mode"] = rng.choice(["UPI", "Credit Card", "Debit Card", "Cash", "Net Banking"], N_ROWS)

    # ---- inject realistic dirt -------------------------------------------------
    df.loc[rng.choice(N_ROWS, 120, replace=False), "email"] = np.nan
    df.loc[rng.choice(N_ROWS, 90, replace=False), "gender"] = np.nan
    df.loc[rng.choice(N_ROWS, 80, replace=False), "payment_mode"] = np.nan
    df["age"] = df["age"].astype("float")
    df.loc[rng.choice(N_ROWS, 60, replace=False), "age"] = np.nan
    up = rng.choice(N_ROWS, 250, replace=False)
    df.loc[up, "city"] = df.loc[up, "city"].str.upper()
    sp = rng.choice(N_ROWS, 250, replace=False)
    df.loc[sp, "customer_name"] = "  " + df.loc[sp, "customer_name"] + " "
    df.loc[rng.choice(N_ROWS, 40, replace=False), "quantity"] = 0        # invalid -> rejected by ETL
    df.loc[rng.choice(N_ROWS, 25, replace=False), "unit_price"] = -1.0   # invalid -> rejected by ETL
    dup_rows = df.sample(150, random_state=SEED)                         # exact duplicates
    df = pd.concat([df.iloc[: N_ROWS - 150], dup_rows]).reset_index(drop=True)
    df = df.sample(frac=1, random_state=SEED).reset_index(drop=True)

    RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(RAW_CSV, index=False)
    print(f"Wrote {len(df):,} raw rows -> {RAW_CSV}")


if __name__ == "__main__":
    main()
