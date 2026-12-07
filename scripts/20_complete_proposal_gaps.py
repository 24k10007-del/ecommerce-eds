from pathlib import Path
import json
import pandas as pd

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

EPE_FILE = BASE_DIR / "data/silver/epe/epe_ecommerce_benchmarks.csv"
REVIEWS_FILE = BASE_DIR / "data/silver/olist/reviews.parquet"

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)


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


# 1. LOAD EPE BENCHMARKS
print("\n1. PROCESSING EPE BENCHMARKS")

if not EPE_FILE.exists():
    raise FileNotFoundError(f"EPE file not found: {EPE_FILE}")

epe = pd.read_csv(EPE_FILE)

# Preserve every original source field.
epe_records = [
    json.dumps(row, ensure_ascii=False, default=str)
    for row in epe.to_dict(orient="records")
]

with engine.begin() as conn:

    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS ecommerce_market_benchmarks (
            benchmark_id BIGSERIAL PRIMARY KEY,
            source_name TEXT NOT NULL,
            source_file TEXT NOT NULL,
            benchmark_data JSONB NOT NULL,
            loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """))

    conn.execute(text("""
        DELETE FROM ecommerce_market_benchmarks
        WHERE source_name = 'EPE'
          AND source_file = 'epe_ecommerce_benchmarks.csv'
    """))

    for record in epe_records:
        conn.execute(
            text("""
                INSERT INTO ecommerce_market_benchmarks
                (source_name, source_file, benchmark_data)
                VALUES (
                    'EPE',
                    'epe_ecommerce_benchmarks.csv',
                    CAST(:record AS JSONB)
                )
            """),
            {"record": record}
        )

    epe_count = conn.execute(text("""
        SELECT COUNT(*)
        FROM ecommerce_market_benchmarks
        WHERE source_name = 'EPE'
    """)).scalar_one()

print(f"EPE source records loaded: {epe_count}")


# 2. CUSTOMER REVIEW COMMENT ANALYSIS
print("\n2. PROCESSING CUSTOMER REVIEW COMMENTS")

if not REVIEWS_FILE.exists():
    raise FileNotFoundError(
        f"Reviews file not found: {REVIEWS_FILE}"
    )

reviews = pd.read_parquet(REVIEWS_FILE)

required_columns = {
    "review_id",
    "review_score",
    "review_comment_title",
    "review_comment_message"
}

missing_columns = required_columns - set(reviews.columns)

if missing_columns:
    raise ValueError(
        f"Missing review columns: {sorted(missing_columns)}"
    )

reviews["review_comment_title"] = (
    reviews["review_comment_title"]
    .fillna("")
    .astype(str)
    .str.strip()
)

reviews["review_comment_message"] = (
    reviews["review_comment_message"]
    .fillna("")
    .astype(str)
    .str.strip()
)

reviews["has_title"] = (
    reviews["review_comment_title"] != ""
)

reviews["has_message"] = (
    reviews["review_comment_message"] != ""
)

reviews["has_comment"] = (
    reviews["has_title"] | reviews["has_message"]
)

reviews["comment_length"] = (
    reviews["review_comment_title"].str.len()
    + reviews["review_comment_message"].str.len()
)

total_reviews = len(reviews)
reviews_with_comments = int(reviews["has_comment"].sum())
reviews_without_comments = total_reviews - reviews_with_comments

title_count = int(reviews["has_title"].sum())
message_count = int(reviews["has_message"].sum())

average_comment_length = (
    reviews.loc[
        reviews["has_comment"],
        "comment_length"
    ].mean()
)

average_comment_length = (
    0 if pd.isna(average_comment_length)
    else round(float(average_comment_length), 2)
)

comment_metrics = [
    ("total_reviews", total_reviews),
    ("reviews_with_comments", reviews_with_comments),
    ("reviews_without_comments", reviews_without_comments),
    ("reviews_with_title", title_count),
    ("reviews_with_message", message_count),
    ("average_comment_length", average_comment_length)
]

comment_summary = pd.DataFrame(
    comment_metrics,
    columns=["metric_name", "metric_value"]
)

with engine.begin() as conn:

    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS gold_review_comment_analysis (
            metric_name TEXT PRIMARY KEY,
            metric_value DOUBLE PRECISION NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """))

    for _, row in comment_summary.iterrows():

        conn.execute(
            text("""
                INSERT INTO gold_review_comment_analysis
                    (metric_name, metric_value, updated_at)
                VALUES
                    (:metric_name, :metric_value, CURRENT_TIMESTAMP)
                ON CONFLICT (metric_name)
                DO UPDATE SET
                    metric_value = EXCLUDED.metric_value,
                    updated_at = CURRENT_TIMESTAMP
            """),
            {
                "metric_name": row["metric_name"],
                "metric_value": float(row["metric_value"])
            }
        )

print(f"Total reviews: {total_reviews:,}")
print(f"Reviews with comments: {reviews_with_comments:,}")
print(f"Reviews without comments: {reviews_without_comments:,}")
print(f"Reviews with title: {title_count:,}")
print(f"Reviews with message: {message_count:,}")
print(f"Average comment length: {average_comment_length}")


# 3. SAVE DOCUMENTATION / METADATA
metadata = {
    "project": "E-Commerce Analytics Platform",
    "additional_sources": {
        "EPE": {
            "source_file": str(EPE_FILE.relative_to(BASE_DIR)),
            "loaded_records": int(epe_count),
            "database_table": "ecommerce_market_benchmarks"
        }
    },
    "customer_review_analysis": {
        "source_file": str(REVIEWS_FILE.relative_to(BASE_DIR)),
        "total_reviews": int(total_reviews),
        "reviews_with_comments": int(reviews_with_comments),
        "reviews_without_comments": int(reviews_without_comments),
        "reviews_with_title": int(title_count),
        "reviews_with_message": int(message_count),
        "average_comment_length": average_comment_length,
        "database_table": "gold_review_comment_analysis"
    },
    "notes": [
        "EPE values are external market benchmarks, not Olist transaction values.",
        "Comment analysis measures comment availability and length.",
        "This process does not perform AI sentiment classification.",
        "Original review records are preserved."
    ]
}

metadata_file = REPORT_DIR / "additional_implementation_metadata.json"

with open(metadata_file, "w", encoding="utf-8") as file:
    json.dump(metadata, file, indent=4, ensure_ascii=False)


# 4. VERIFY DATABASE TABLES
print("\n3. DATABASE VERIFICATION")

with engine.connect() as conn:

    for table in [
        "ecommerce_market_benchmarks",
        "gold_review_comment_analysis"
    ]:

        count = conn.execute(
            text(f'SELECT COUNT(*) FROM public."{table}"')
        ).scalar_one()

        print(f"{table}: {count} records")

print("\nIMPLEMENTATION COMPLETED")
print(f"Metadata saved: {metadata_file}")