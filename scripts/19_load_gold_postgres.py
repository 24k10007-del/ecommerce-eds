from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).resolve().parents[1]
GOLD_DIR = BASE_DIR / "data" / "gold"

load_dotenv(BASE_DIR / ".env")

required_vars = [
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD"
]

missing_vars = [
    var for var in required_vars
    if not os.getenv(var)
]

if missing_vars:
    raise ValueError(
        f"Missing environment variables: {missing_vars}"
    )

db_url = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT")),
    database=os.getenv("DB_NAME")
)

engine = create_engine(db_url)


# GOLD DATASETS
datasets = {
    "gold_sales_daily": "gold_sales_daily.parquet",
    "gold_product_performance": "gold_product_performance.parquet",
    "gold_customer_satisfaction": "gold_customer_satisfaction.parquet"
}

print("=" * 75)
print("GOLD LAYER - POSTGRESQL LOADING")
print("=" * 75)


# TEST CONNECTION
with engine.connect() as connection:
    database_name = connection.execute(
        text("SELECT current_database()")
    ).scalar()

    database_user = connection.execute(
        text("SELECT current_user")
    ).scalar()

print(f"\nDatabase : {database_name}")
print(f"User     : {database_user}")


# LOAD DATASETS
loading_results = []

for table_name, filename in datasets.items():

    print(f"\nLoading {table_name}...")

    file_path = GOLD_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(file_path)

    df = pd.read_parquet(file_path)

    source_rows = len(df)

    # Replace only the corresponding Gold table
    df.to_sql(
        name=table_name,
        con=engine,
        if_exists="replace",
        index=False,
        chunksize=5000
    )

    # Verify loaded row count
    with engine.connect() as connection:
        database_rows = connection.execute(
            text(f'SELECT COUNT(*) FROM "{table_name}"')
        ).scalar()

    if database_rows != source_rows:
        raise ValueError(
            f"Row count mismatch in {table_name}: "
            f"source={source_rows}, database={database_rows}"
        )

    loading_results.append({
        "table": table_name,
        "source_rows": source_rows,
        "database_rows": int(database_rows),
        "status": "PASS"
    })

    print(f"Source rows   : {source_rows:,}")
    print(f"Database rows : {database_rows:,}")
    print("Status        : PASS")


# FINAL SUMMARY
print("\n" + "=" * 75)
print("POSTGRESQL LOADING SUMMARY")
print("=" * 75)

for result in loading_results:
    print(
        f"{result['table']:<35} "
        f"{result['database_rows']:>10,} rows "
        f"{result['status']}"
    )

print("\nTotal tables loaded:", len(loading_results))
print("Total rows loaded:", sum(
    item["database_rows"] for item in loading_results
))

print("\nALL POSTGRESQL LOADING VALIDATIONS PASSED")
print("=" * 75)

engine.dispose()