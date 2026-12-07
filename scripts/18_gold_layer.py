from pathlib import Path
import pandas as pd
import json

BASE_DIR = Path(__file__).resolve().parents[1]

SILVER_DIR = BASE_DIR / "data" / "silver" / "olist"
GOLD_DIR = BASE_DIR / "data" / "gold"

GOLD_DIR.mkdir(parents=True, exist_ok=True)

# LOAD SILVER DATA
print("=" * 75)
print("ECOMMERCE ANALYTICS - GOLD LAYER")
print("=" * 75)

print("\n[1] Loading Silver datasets...")

orders = pd.read_parquet(SILVER_DIR / "orders.parquet")
items = pd.read_parquet(SILVER_DIR / "order_items.parquet")
payments = pd.read_parquet(SILVER_DIR / "payments.parquet")
products = pd.read_parquet(SILVER_DIR / "products.parquet")
translation = pd.read_parquet(
    SILVER_DIR / "category_translation.parquet"
)
reviews = pd.read_parquet(SILVER_DIR / "reviews.parquet")
customers = pd.read_parquet(
    SILVER_DIR / "customers_enriched.parquet"
)

print(f"Orders       : {len(orders):,}")
print(f"Order items  : {len(items):,}")
print(f"Payments     : {len(payments):,}")
print(f"Products     : {len(products):,}")
print(f"Reviews      : {len(reviews):,}")
print(f"Customers    : {len(customers):,}")


# GOLD 1 - SALES ANALYTICS
print("\n[2] Building Gold Sales Daily...")

# Aggregate order items at order level
item_agg = (
    items.groupby("order_id", as_index=False)
    .agg(
        total_items=("order_item_id", "count"),
        total_product_sales=("price", "sum"),
        total_freight=("freight_value", "sum")
    )
)

# Aggregate payments at order level
payment_agg = (
    payments.groupby("order_id", as_index=False)
    .agg(
        total_payment_value=("payment_value", "sum"),
        payment_records=("payment_sequential", "count")
    )
)

# Merge order-level aggregates into orders
sales_orders = orders.merge(
    item_agg,
    on="order_id",
    how="left",
    validate="one_to_one"
)

sales_orders = sales_orders.merge(
    payment_agg,
    on="order_id",
    how="left",
    validate="one_to_one"
)

# Fill zero only when no associated item/payment records exist
numeric_columns = [
    "total_items",
    "total_product_sales",
    "total_freight",
    "total_payment_value",
    "payment_records"
]

sales_orders[numeric_columns] = (
    sales_orders[numeric_columns].fillna(0)
)

# Derive purchase date
sales_orders["purchase_date"] = (
    sales_orders["order_purchase_timestamp"].dt.date
)

# Daily metrics grouped by purchase date and order status
gold_sales_daily = (
    sales_orders.groupby(
        ["purchase_date", "order_status"],
        as_index=False,
        dropna=False
    )
    .agg(
        total_orders=("order_id", "nunique"),
        total_items=("total_items", "sum"),
        total_product_sales=("total_product_sales", "sum"),
        total_freight=("total_freight", "sum"),
        total_payment_value=("total_payment_value", "sum"),
        total_payment_records=("payment_records", "sum")
    )
)

gold_sales_daily["purchase_date"] = pd.to_datetime(
    gold_sales_daily["purchase_date"]
)

gold_sales_daily["total_product_sales"] = (
    gold_sales_daily["total_product_sales"].round(2)
)

gold_sales_daily["total_freight"] = (
    gold_sales_daily["total_freight"].round(2)
)

gold_sales_daily["total_payment_value"] = (
    gold_sales_daily["total_payment_value"].round(2)
)

gold_sales_daily = gold_sales_daily.sort_values(
    ["purchase_date", "order_status"]
).reset_index(drop=True)

sales_path = GOLD_DIR / "gold_sales_daily.parquet"
gold_sales_daily.to_parquet(sales_path, index=False)


# GOLD 2 - PRODUCT ANALYTICS
print("\n[3] Building Gold Product Performance...")

# Add English category translation
product_reference = products.merge(
    translation,
    on="product_category_name",
    how="left",
    validate="many_to_one"
)

product_reference["product_category_name_english"] = (
    product_reference["product_category_name_english"]
    .fillna("Unknown")
)

# Aggregate sales at product level
product_sales = (
    items.groupby("product_id", as_index=False)
    .agg(
        units_sold=("order_item_id", "count"),
        total_orders=("order_id", "nunique"),
        total_product_sales=("price", "sum"),
        total_freight=("freight_value", "sum")
    )
)

# Preserve products that have no recorded sales
gold_product_performance = product_reference.merge(
    product_sales,
    on="product_id",
    how="left",
    validate="one_to_one"
)

product_numeric_columns = [
    "units_sold",
    "total_orders",
    "total_product_sales",
    "total_freight"
]

gold_product_performance[product_numeric_columns] = (
    gold_product_performance[product_numeric_columns].fillna(0)
)

gold_product_performance["units_sold"] = (
    gold_product_performance["units_sold"].astype("int64")
)

gold_product_performance["total_orders"] = (
    gold_product_performance["total_orders"].astype("int64")
)

gold_product_performance["total_product_sales"] = (
    gold_product_performance["total_product_sales"].round(2)
)

gold_product_performance["total_freight"] = (
    gold_product_performance["total_freight"].round(2)
)

gold_product_performance = gold_product_performance.sort_values(
    "total_product_sales",
    ascending=False
).reset_index(drop=True)

gold_product_performance.insert(
    0,
    "product_sales_rank",
    range(1, len(gold_product_performance) + 1)
)

product_path = GOLD_DIR / "gold_product_performance.parquet"
gold_product_performance.to_parquet(product_path, index=False)


# GOLD 3 - CUSTOMER SATISFACTION ANALYTICS
print("\n[4] Building Gold Customer Satisfaction...")

# Connect reviews to orders to identify customers
review_orders = reviews.merge(
    orders[["order_id", "customer_id"]],
    on="order_id",
    how="left",
    validate="many_to_one"
)

# Enrich customer information with IBGE region
review_customers = review_orders.merge(
    customers[
        [
            "customer_id",
            "customer_state",
            "state_name",
            "region_name",
            "ibge_match_status"
        ]
    ],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# Preserve unmatched location records
review_customers["region_name"] = (
    review_customers["region_name"].fillna("Unknown")
)

review_customers["state_name"] = (
    review_customers["state_name"].fillna("Unknown")
)

review_customers["ibge_match_status"] = (
    review_customers["ibge_match_status"].fillna("UNMATCHED")
)

# Count only records with valid review scores
valid_reviews = review_customers[
    review_customers["review_score"].notna()
].copy()

# Derive satisfaction indicators
valid_reviews["positive_review"] = (
    valid_reviews["review_score"] >= 4
).astype(int)

valid_reviews["negative_review"] = (
    valid_reviews["review_score"] <= 2
).astype(int)

valid_reviews["has_comment"] = (
    valid_reviews["review_comment_message"]
    .fillna("")
    .str.strip()
    .ne("")
    .astype(int)
)

# Aggregate satisfaction by IBGE region and state
gold_customer_satisfaction = (
    valid_reviews.groupby(
        ["region_name", "state_name", "customer_state"],
        as_index=False,
        dropna=False
    )
    .agg(
        total_reviews=("review_id", "count"),
        average_review_score=("review_score", "mean"),
        positive_reviews=("positive_review", "sum"),
        negative_reviews=("negative_review", "sum"),
        reviews_with_comment=("has_comment", "sum"),
        matched_customer_records=("ibge_match_status", lambda x: (x == "MATCHED").sum()),
        unmatched_customer_records=("ibge_match_status", lambda x: (x == "UNMATCHED").sum())
    )
)

gold_customer_satisfaction["average_review_score"] = (
    gold_customer_satisfaction["average_review_score"].round(2)
)

gold_customer_satisfaction["positive_review_percentage"] = (
    gold_customer_satisfaction["positive_reviews"]
    / gold_customer_satisfaction["total_reviews"] * 100
).round(2)

gold_customer_satisfaction["negative_review_percentage"] = (
    gold_customer_satisfaction["negative_reviews"]
    / gold_customer_satisfaction["total_reviews"] * 100
).round(2)

gold_customer_satisfaction = (
    gold_customer_satisfaction.sort_values(
        "total_reviews",
        ascending=False
    ).reset_index(drop=True)
)

satisfaction_path = (
    GOLD_DIR / "gold_customer_satisfaction.parquet"
)

gold_customer_satisfaction.to_parquet(
    satisfaction_path,
    index=False
)


# VALIDATION
print("\n[5] Validating Gold datasets...")

validation = {
    "sales": {
        "rows": int(len(gold_sales_daily)),
        "source_orders": int(len(orders)),
        "orders_represented": int(
            gold_sales_daily["total_orders"].sum()
        ),
        "unique_dates": int(
            gold_sales_daily["purchase_date"].nunique()
        )
    },
    "products": {
        "rows": int(len(gold_product_performance)),
        "source_products": int(len(products)),
        "unique_products": int(
            gold_product_performance["product_id"].nunique()
        ),
        "total_units_sold": int(
            gold_product_performance["units_sold"].sum()
        )
    },
    "customer_satisfaction": {
        "rows": int(len(gold_customer_satisfaction)),
        "source_reviews": int(len(valid_reviews)),
        "reviews_represented": int(
            gold_customer_satisfaction["total_reviews"].sum()
        )
    }
}

# Critical consistency checks
assert (
    validation["sales"]["orders_represented"] == len(orders)
), "Sales order count mismatch."

assert (
    validation["products"]["unique_products"] == len(products)
), "Product count mismatch."

assert (
    validation["products"]["total_units_sold"] == len(items)
), "Product item count mismatch."

assert (
    validation["customer_satisfaction"]["reviews_represented"]
    == len(valid_reviews)
), "Review count mismatch."


# SAVE METADATA
metadata = {
    "project": "E-Commerce Analytics Platform",
    "layer": "Gold",
    "datasets": {
        "gold_sales_daily": {
            "file": "gold_sales_daily.parquet",
            "description": "Daily sales and payment metrics grouped by purchase date and order status.",
            "grain": "One row per purchase date and order status.",
            "metrics": [
                "total_orders",
                "total_items",
                "total_product_sales",
                "total_freight",
                "total_payment_value",
                "total_payment_records"
            ]
        },
        "gold_product_performance": {
            "file": "gold_product_performance.parquet",
            "description": "Product-level sales performance enriched with English category names.",
            "grain": "One row per product.",
            "metrics": [
                "units_sold",
                "total_orders",
                "total_product_sales",
                "total_freight",
                "product_sales_rank"
            ]
        },
        "gold_customer_satisfaction": {
            "file": "gold_customer_satisfaction.parquet",
            "description": "Customer review and satisfaction metrics grouped by IBGE region and state.",
            "grain": "One row per region, state name, and customer state code.",
            "metrics": [
                "total_reviews",
                "average_review_score",
                "positive_reviews",
                "negative_reviews",
                "positive_review_percentage",
                "negative_review_percentage",
                "reviews_with_comment"
            ]
        }
    },
    "validation": validation
}

metadata_path = GOLD_DIR / "gold_layer_metadata.json"

with open(metadata_path, "w", encoding="utf-8") as f:
    json.dump(metadata, f, indent=4, ensure_ascii=False)


# FINAL SUMMARY
print("\n" + "=" * 75)
print("GOLD LAYER BUILD SUMMARY")
print("=" * 75)

print("\n1. GOLD SALES DAILY")
print(f"Rows                  : {len(gold_sales_daily):,}")
print(f"Orders represented    : {validation['sales']['orders_represented']:,}")
print(f"Unique purchase dates : {validation['sales']['unique_dates']:,}")
print(f"Output                : {sales_path}")

print("\n2. GOLD PRODUCT PERFORMANCE")
print(f"Rows                  : {len(gold_product_performance):,}")
print(f"Unique products       : {validation['products']['unique_products']:,}")
print(f"Total units sold      : {validation['products']['total_units_sold']:,}")
print(f"Output                : {product_path}")

print("\n3. GOLD CUSTOMER SATISFACTION")
print(f"Rows                  : {len(gold_customer_satisfaction):,}")
print(f"Reviews represented   : {validation['customer_satisfaction']['reviews_represented']:,}")
print(f"Output                : {satisfaction_path}")

print("\nMetadata:", metadata_path)

print("\nALL GOLD LAYER VALIDATIONS PASSED")
print("GOLD LAYER BUILD COMPLETED")
print("=" * 75)