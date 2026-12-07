from pathlib import Path
import pandas as pd
import unicodedata
import re
import json

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "silver"
REPORT_DIR = BASE_DIR / "reports" / "data_quality"

OUTPUT_DIR = DATA_DIR / "olist"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

customers = pd.read_parquet(
    DATA_DIR / "olist" / "customers.parquet"
)

ibge = pd.read_csv(
    DATA_DIR / "ibge" / "ibge_municipalities.csv"
)

def normalize_text(value):
    if pd.isna(value):
        return None

    value = str(value).strip().lower()
    value = unicodedata.normalize("NFKD", value)

    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )

    value = re.sub(r"[^a-z0-9]+", " ", value)
    value = re.sub(r"\s+", " ", value).strip()

    return value

# Preserve original customer data
customers_enriched = customers.copy()

customers_enriched["city_key"] = (
    customers_enriched["customer_city"].apply(normalize_text)
)

customers_enriched["state_key"] = (
    customers_enriched["customer_state"].apply(normalize_text)
)

# Prepare IBGE reference
ibge_ref = ibge.copy()

ibge_ref["city_key"] = (
    ibge_ref["municipality_name"].apply(normalize_text)
)

ibge_ref["state_key"] = (
    ibge_ref["state_abbreviation"].apply(normalize_text)
)

# Select enrichment columns
ibge_columns = [
    "city_key",
    "state_key",
    "ibge_municipality_id",
    "municipality_name",
    "state_name",
    "region_name",
    "microregion_name",
    "mesoregion_name",
    "immediate_region_name",
    "intermediate_region_name"
]

ibge_ref = ibge_ref[ibge_columns]

# Ensure reference key uniqueness
if ibge_ref.duplicated(
    subset=["city_key", "state_key"]
).any():
    raise ValueError("Duplicate IBGE matching keys detected.")

# Left join: preserve all Olist customers
customers_enriched = customers_enriched.merge(
    ibge_ref,
    on=["city_key", "state_key"],
    how="left",
    validate="many_to_one"
)

# Add matching status
customers_enriched["ibge_match_status"] = (
    customers_enriched["ibge_municipality_id"]
    .notna()
    .map({
        True: "MATCHED",
        False: "UNMATCHED"
    })
)

# Remove temporary matching keys
customers_enriched.drop(
    columns=["city_key", "state_key"],
    inplace=True
)

# Validate row preservation
if len(customers_enriched) != len(customers):
    raise ValueError("Customer row count changed after integration.")

if customers_enriched["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer_id detected after integration.")

# Summary
matched_count = int(
    (customers_enriched["ibge_match_status"] == "MATCHED").sum()
)

unmatched_count = int(
    (customers_enriched["ibge_match_status"] == "UNMATCHED").sum()
)

matching_rate = (
    matched_count / len(customers_enriched) * 100
    if len(customers_enriched) else 0
)

# Save enriched Silver dataset
output_path = OUTPUT_DIR / "customers_enriched.parquet"

customers_enriched.to_parquet(
    output_path,
    index=False
)

# Save metadata
metadata = {
    "dataset": "customers_enriched",
    "source": [
        "Olist customers Silver",
        "IBGE municipalities Silver"
    ],
    "integration_method": "Left join using normalized city and state abbreviation",
    "matching_policy": "Exact normalized matching only; no fuzzy automatic matching",
    "total_customer_records": int(len(customers_enriched)),
    "matched_records": matched_count,
    "unmatched_records": unmatched_count,
    "matching_rate_percentage": round(matching_rate, 2),
    "original_customer_columns_preserved": True,
    "unmatched_records_preserved": True,
    "output_file": str(output_path)
}

metadata_path = OUTPUT_DIR / "customers_enriched_metadata.json"

with open(metadata_path, "w", encoding="utf-8") as f:
    json.dump(metadata, f, indent=4, ensure_ascii=False)

print("=" * 75)
print("CUSTOMER - IBGE DATA INTEGRATION")
print("=" * 75)

print(f"Original customers : {len(customers):,}")
print(f"Enriched customers : {len(customers_enriched):,}")
print(f"Matched records    : {matched_count:,}")
print(f"Unmatched records  : {unmatched_count:,}")
print(f"Matching rate      : {matching_rate:.2f}%")
print(f"Output columns     : {len(customers_enriched.columns)}")

print("\nMatch status:")
print(
    customers_enriched["ibge_match_status"]
    .value_counts()
    .to_string()
)

print("\nOutput:", output_path)
print("Metadata:", metadata_path)

print("\nCUSTOMER - IBGE INTEGRATION COMPLETED")
print("=" * 75)