from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")

SILVER_OLIST = BASE_DIR / "data/silver/olist"
SILVER_IBGE = BASE_DIR / "data/silver/ibge"

# DATABASE CONNECTION
url = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME")
)

engine = create_engine(url, pool_pre_ping=True)


# DATABASE TABLE DEFINITIONS
DDL = [

    """
    CREATE TABLE IF NOT EXISTS customers (
        customer_id VARCHAR(50) PRIMARY KEY,
        customer_unique_id VARCHAR(50),
        customer_zip_code_prefix INTEGER,
        customer_city TEXT,
        customer_state VARCHAR(2)
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS orders (
        order_id VARCHAR(50) PRIMARY KEY,
        customer_id VARCHAR(50) NOT NULL,
        order_status VARCHAR(30),
        order_purchase_timestamp TIMESTAMP,
        order_approved_at TIMESTAMP,
        order_delivered_carrier_date TIMESTAMP,
        order_delivered_customer_date TIMESTAMP,
        order_estimated_delivery_date TIMESTAMP,

        CONSTRAINT fk_orders_customer
            FOREIGN KEY (customer_id)
            REFERENCES customers(customer_id)
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS sellers (
        seller_id VARCHAR(50) PRIMARY KEY,
        seller_zip_code_prefix INTEGER,
        seller_city TEXT,
        seller_state VARCHAR(2)
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS products (
        product_id VARCHAR(50) PRIMARY KEY,
        product_category_name TEXT,
        product_name_lenght DOUBLE PRECISION,
        product_description_lenght DOUBLE PRECISION,
        product_photos_qty DOUBLE PRECISION,
        product_weight_g DOUBLE PRECISION,
        product_length_cm DOUBLE PRECISION,
        product_height_cm DOUBLE PRECISION,
        product_width_cm DOUBLE PRECISION
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS category_translation (
        product_category_name TEXT PRIMARY KEY,
        product_category_name_english TEXT
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS order_items (
        order_id VARCHAR(50) NOT NULL,
        order_item_id INTEGER NOT NULL,
        product_id VARCHAR(50) NOT NULL,
        seller_id VARCHAR(50) NOT NULL,
        shipping_limit_date TIMESTAMP,
        price DOUBLE PRECISION,
        freight_value DOUBLE PRECISION,

        PRIMARY KEY (order_id, order_item_id),

        CONSTRAINT fk_items_order
            FOREIGN KEY (order_id)
            REFERENCES orders(order_id),

        CONSTRAINT fk_items_product
            FOREIGN KEY (product_id)
            REFERENCES products(product_id),

        CONSTRAINT fk_items_seller
            FOREIGN KEY (seller_id)
            REFERENCES sellers(seller_id)
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS payments (
        order_id VARCHAR(50) NOT NULL,
        payment_sequential INTEGER NOT NULL,
        payment_type VARCHAR(50),
        payment_installments INTEGER,
        payment_value DOUBLE PRECISION,

        PRIMARY KEY (order_id, payment_sequential),

        CONSTRAINT fk_payments_order
            FOREIGN KEY (order_id)
            REFERENCES orders(order_id)
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS reviews (
        review_record_id BIGSERIAL PRIMARY KEY,
        review_id VARCHAR(50),
        order_id VARCHAR(50) NOT NULL,
        review_score INTEGER,
        review_comment_title TEXT,
        review_comment_message TEXT,
        review_creation_date TIMESTAMP,
        review_answer_timestamp TIMESTAMP,

        CONSTRAINT fk_reviews_order
            FOREIGN KEY (order_id)
            REFERENCES orders(order_id)
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS ibge_municipalities (
        ibge_municipality_id BIGINT PRIMARY KEY,
        municipality_name TEXT,
        microregion_name TEXT,
        mesoregion_name TEXT,
        immediate_region_name TEXT,
        intermediate_region_name TEXT,
        state_id BIGINT,
        state_name TEXT,
        state_abbreviation VARCHAR(2),
        region_name TEXT
    )
    """
]


# SOURCE FILES
sources = {
    "customers": SILVER_OLIST / "customers.parquet",
    "orders": SILVER_OLIST / "orders.parquet",
    "sellers": SILVER_OLIST / "sellers.parquet",
    "products": SILVER_OLIST / "products.parquet",
    "category_translation": (
        SILVER_OLIST / "category_translation.parquet"
    ),
    "order_items": SILVER_OLIST / "order_items.parquet",
    "payments": SILVER_OLIST / "payments.parquet",
    "reviews": SILVER_OLIST / "reviews.parquet",
    "ibge_municipalities": (
        SILVER_IBGE / "ibge_municipalities.csv"
    )
}


# LOAD SOURCE DATA
print("=" * 65)
print("LOADING SILVER DATA INTO POSTGRESQL")
print("=" * 65)

dataframes = {}

for table_name, file_path in sources.items():

    if not file_path.exists():
        raise FileNotFoundError(
            f"Source file not found: {file_path}"
        )

    if file_path.suffix == ".parquet":
        df = pd.read_parquet(file_path)
    else:
        df = pd.read_csv(file_path)

    dataframes[table_name] = df

    print(
        f"{table_name}: {len(df):,} rows, "
        f"{len(df.columns)} columns"
    )


# VERIFY SOURCE PRIMARY KEYS
primary_keys = {
    "customers": ["customer_id"],
    "orders": ["order_id"],
    "sellers": ["seller_id"],
    "products": ["product_id"],
    "category_translation": ["product_category_name"],
    "order_items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"],
    "ibge_municipalities": ["ibge_municipality_id"]
}

print("\nVERIFYING PRIMARY KEYS")

for table_name, columns in primary_keys.items():

    df = dataframes[table_name]

    duplicate_count = int(
        df.duplicated(subset=columns).sum()
    )

    null_count = int(
        df[columns].isna().any(axis=1).sum()
    )

    print(
        f"{table_name}: "
        f"duplicates={duplicate_count}, "
        f"null_keys={null_count}"
    )

    if duplicate_count > 0 or null_count > 0:
        raise ValueError(
            f"Invalid primary key data in {table_name}"
        )


# CREATE TABLES AND LOAD DATA
load_order = [
    "customers",
    "sellers",
    "products",
    "category_translation",
    "orders",
    "order_items",
    "payments",
    "reviews",
    "ibge_municipalities"
]

print("\nCREATING DATABASE TABLES AND LOADING DATA")

with engine.begin() as conn:

    # Create tables
    for statement in DDL:
        conn.execute(text(statement))
        
    conn.execute(text("""
        TRUNCATE TABLE
            order_items,
            payments,
            reviews,
            orders,
            products,
            sellers,
            customers,
            category_translation,
            ibge_municipalities
        RESTART IDENTITY CASCADE
    """))

    # Load tables in foreign-key dependency order
    for table_name in load_order:

        df = dataframes[table_name]

        df.to_sql(
            name=table_name,
            con=conn,
            schema="public",
            if_exists="append",
            index=False,
            chunksize=500,
            method="multi"
        )

        print(
            f"LOADED: {table_name} "
            f"({len(df):,} rows)"
        )


# DATABASE VERIFICATION
print("\nVERIFYING POSTGRESQL TABLES")

with engine.connect() as conn:

    for table_name in load_order:

        count = conn.execute(
            text(
                f'SELECT COUNT(*) FROM public."{table_name}"'
            )
        ).scalar_one()

        print(f"{table_name}: {count:,} rows")

print("\nALL OPERATIONAL AND REFERENCE TABLES LOADED")
print("Existing Gold and EPE benchmark tables preserved.")

engine.dispose()