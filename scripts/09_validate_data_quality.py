from pathlib import Path
import pandas as pd
import json

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "silver" / "olist"
REPORT_DIR = BASE_DIR / "reports" / "data_quality"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("OLIST DATA QUALITY VALIDATION")
print("=" * 70)

tables = {
    name: pd.read_parquet(DATA_DIR / f"{name}.parquet")
    for name in [
        "customers",
        "orders",
        "order_items",
        "payments",
        "reviews",
        "products",
        "sellers",
        "category_translation",
    ]
}

# 1. Primary key validation
primary_keys = {
    "customers": ["customer_id"],
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"],
    "products": ["product_id"],
    "sellers": ["seller_id"],
    "category_translation": ["product_category_name"],
}

results = []

for table_name, columns in primary_keys.items():
    df = tables[table_name]

    duplicate_count = int(df.duplicated(subset=columns).sum())
    null_key_count = int(df[columns].isna().any(axis=1).sum())

    results.append({
        "table": table_name,
        "check": "Primary key",
        "column": ", ".join(columns),
        "total_records": len(df),
        "failed_records": duplicate_count + null_key_count,
        "status": (
            "PASS"
            if duplicate_count == 0 and null_key_count == 0
            else "FAIL"
        ),
    })

# 2. Foreign key validation
foreign_keys = [
    ("orders", "customer_id", "customers", "customer_id"),
    ("order_items", "order_id", "orders", "order_id"),
    ("order_items", "product_id", "products", "product_id"),
    ("order_items", "seller_id", "sellers", "seller_id"),
    ("payments", "order_id", "orders", "order_id"),
    ("reviews", "order_id", "orders", "order_id"),
]

for child, child_col, parent, parent_col in foreign_keys:
    child_values = tables[child][child_col].dropna()
    parent_values = set(tables[parent][parent_col].dropna())

    invalid_count = int((~child_values.isin(parent_values)).sum())

    results.append({
        "table": child,
        "check": "Foreign key",
        "column": child_col,
        "total_records": len(child_values),
        "failed_records": invalid_count,
        "status": "PASS" if invalid_count == 0 else "FAIL",
    })

# 3. Review score validity
reviews = tables["reviews"]
invalid_scores = int(
    (~reviews["review_score"].between(1, 5)).sum()
)

results.append({
    "table": "reviews",
    "check": "Review score validity",
    "column": "review_score",
    "total_records": len(reviews),
    "failed_records": invalid_scores,
    "status": "PASS" if invalid_scores == 0 else "FAIL",
})

# 4. Order status validity
valid_statuses = {
    "delivered",
    "shipped",
    "canceled",
    "unavailable",
    "invoiced",
    "processing",
    "created",
    "approved",
}

orders = tables["orders"]
invalid_statuses = int(
    (~orders["order_status"].isin(valid_statuses)).sum()
)

results.append({
    "table": "orders",
    "check": "Order status validity",
    "column": "order_status",
    "total_records": len(orders),
    "failed_records": invalid_statuses,
    "status": "PASS" if invalid_statuses == 0 else "FAIL",
})


# 5. Positive price and payment validation
items = tables["order_items"]

invalid_prices = int(
    ((items["price"] <= 0) | (items["freight_value"] < 0)).sum()
)

results.append({
    "table": "order_items",
    "check": "Price and freight validity",
    "column": "price, freight_value",
    "total_records": len(items),
    "failed_records": invalid_prices,
    "status": "PASS" if invalid_prices == 0 else "FAIL",
})

# 6. Payment value validation
payments = tables["payments"]

negative_payments = int(
    (payments["payment_value"] < 0).sum()
)

zero_payments = int(
    (payments["payment_value"] == 0).sum()
)

results.append({
    "table": "payments",
    "check": "Negative payment value",
    "column": "payment_value",
    "total_records": len(payments),
    "failed_records": negative_payments,
    "status": "PASS" if negative_payments == 0 else "FAIL",
})

results.append({
    "table": "payments",
    "check": "Zero payment value anomaly",
    "column": "payment_value",
    "total_records": len(payments),
    "failed_records": zero_payments,
    "status": "REVIEW" if zero_payments > 0 else "PASS",
})

# Simpan hasil validasi
report = pd.DataFrame(results)

output_csv = REPORT_DIR / "data_quality_validation.csv"
report.to_csv(output_csv, index=False)

output_json = REPORT_DIR / "data_quality_validation.json"
with open(output_json, "w", encoding="utf-8") as file:
    json.dump(results, file, indent=4, ensure_ascii=False)

print(report.to_string(index=False))

print("\n" + "=" * 70)
print(f"Total checks : {len(report)}")
print(f"Passed       : {(report['status'] == 'PASS').sum()}")
print(f"Failed       : {(report['status'] == 'FAIL').sum()}")
print(f"CSV report   : {output_csv}")
print(f"JSON report  : {output_json}")
print("=" * 70)