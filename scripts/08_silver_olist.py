from pathlib import Path
import pandas as pd
import json

BASE_DIR = Path(__file__).resolve().parents[1]

BRONZE_DIR = BASE_DIR / "data" / "bronze" / "olist"
SILVER_DIR = BASE_DIR / "data" / "silver" / "olist"

SILVER_DIR.mkdir(parents=True, exist_ok=True)

FILES = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

DATE_COLUMNS = {
    "orders": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "order_items": ["shipping_limit_date"],
    "reviews": [
        "review_creation_date",
        "review_answer_timestamp",
    ],
}

results = []

print("=" * 70)
print("OLIST SILVER LAYER TRANSFORMATION")
print("=" * 70)

for table_name, filename in FILES.items():
    input_file = BRONZE_DIR / filename

    if not input_file.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {input_file}")

    df = pd.read_csv(input_file, low_memory=False)

    original_rows = len(df)

    df.columns = df.columns.str.strip().str.lower()

    # Rapikan teks tanpa mengubah missing values
    for column in df.select_dtypes(include=["object"]).columns:
        df[column] = df[column].apply(
            lambda value: value.strip() if isinstance(value, str) else value
        )

    # Konversi kolom tanggal
    for column in DATE_COLUMNS.get(table_name, []):
        df[column] = pd.to_datetime(
            df[column],
            errors="coerce"
        )

    # Konversi kolom numerik
    numeric_columns = {
        "order_items": ["order_item_id", "price", "freight_value"],
        "payments": [
            "payment_sequential",
            "payment_installments",
            "payment_value",
        ],
        "reviews": ["review_score"],
        "products": [
            "product_name_lenght",
            "product_description_lenght",
            "product_photos_qty",
            "product_weight_g",
            "product_length_cm",
            "product_height_cm",
            "product_width_cm",
        ],
    }

    for column in numeric_columns.get(table_name, []):
        df[column] = pd.to_numeric(df[column], errors="coerce")

    # Simpan sebagai Parquet
    output_file = SILVER_DIR / f"{table_name}.parquet"
    df.to_parquet(output_file, index=False, engine="pyarrow")

    result = {
        "table": table_name,
        "source_file": filename,
        "rows_before": original_rows,
        "rows_after": len(df),
        "columns": len(df.columns),
        "missing_values": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "output_file": str(output_file.relative_to(BASE_DIR)),
    }

    results.append(result)

    print(f"\nTable: {table_name}")
    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")
    print(f"Missing values: {result['missing_values']:,}")
    print(f"Duplicate rows: {result['duplicate_rows']:,}")
    print(f"Output: {output_file.name}")

# Simpan metadata transformasi
metadata_file = SILVER_DIR / "transformation_metadata.json"

with open(metadata_file, "w", encoding="utf-8") as file:
    json.dump(results, file, ensure_ascii=False, indent=4)

print("\n" + "=" * 70)
print("OLIST SILVER TRANSFORMATION COMPLETED")
print(f"Tables processed: {len(results)}")
print(f"Metadata: {metadata_file}")
print("=" * 70)