"""Generates SYNTHETIC demo datasets. This is not real company data."""
from pathlib import Path

import numpy as np
import pandas as pd

PRODUCTS = {
    "Laptop Pro": ("Electronics", 1200.0),
    "Wireless Mouse": ("Electronics", 25.0),
    "Desk Chair": ("Furniture", 180.0),
    "Standing Desk": ("Furniture", 450.0),
    "Notebook Pack": ("Stationery", 8.0),
    "Gel Pens": ("Stationery", 5.0),
}
REGIONS = ["North", "South", "East", "West", "Central"]
CUSTOMERS = [f"Customer {i:03d}" for i in range(1, 41)]


def build_sales(rows: int = 400, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    names = list(PRODUCTS)
    start = pd.Timestamp("2025-01-01")
    records = []
    for i in range(rows):
        product = names[rng.integers(len(names))]
        category, price = PRODUCTS[product]
        qty = int(rng.integers(1, 6))
        unit = round(price * rng.uniform(0.95, 1.05), 2)
        revenue = round(unit * qty, 2)
        cost = round(revenue * rng.uniform(0.55, 0.75), 2)
        records.append({
            "Order ID": f"SO-{i + 1:05d}",
            "Order Date": (start + pd.Timedelta(days=int(rng.integers(0, 365)))).date().isoformat(),
            "Customer Name": CUSTOMERS[rng.integers(len(CUSTOMERS))],
            "Product": product,
            "Category": category,
            "Region": REGIONS[rng.integers(len(REGIONS))],
            "Quantity": qty,
            "Unit Price": unit,
            "Revenue": revenue,
            "Cost": cost,
            "Profit": round(revenue - cost, 2),
        })
    return pd.DataFrame(records).sort_values("Order Date").reset_index(drop=True)


def build_messy(clean: pd.DataFrame) -> pd.DataFrame:
    """Adds missing values, inconsistent text and duplicate rows to demonstrate cleaning."""
    messy = clean.head(60).copy()
    messy.loc[messy.index[::7], "Region"] = np.nan
    messy.loc[messy.index[::11], "Cost"] = np.nan
    idx = messy.index[1::5]
    messy.loc[idx, "Region"] = messy.loc[idx, "Region"].str.upper()
    return pd.concat([messy, messy.iloc[:5]]).reset_index(drop=True)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent
    sales = build_sales()
    sales.to_csv(out / "sales_demo.csv", index=False)
    build_messy(sales).to_csv(out / "messy_demo.csv", index=False)
    print("Wrote sales_demo.csv and messy_demo.csv (synthetic demo data)")
