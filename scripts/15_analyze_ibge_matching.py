from pathlib import Path
import pandas as pd
import unicodedata
import re

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "silver"
REPORT_DIR = BASE_DIR / "reports" / "data_quality"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

customers = pd.read_parquet(DATA_DIR / "olist" / "customers.parquet")
ibge = pd.read_csv(DATA_DIR / "ibge" / "ibge_municipalities.csv")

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

# Create normalized matching keys
customers["city_key"] = customers["customer_city"].apply(normalize_text)
customers["state_key"] = customers["customer_state"].apply(normalize_text)

ibge["city_key"] = ibge["municipality_name"].apply(normalize_text)
ibge["state_key"] = ibge["state_abbreviation"].apply(normalize_text)

# Check duplicate normalized keys in IBGE
ibge_duplicates = ibge[
    ibge.duplicated(
        subset=["city_key", "state_key"],
        keep=False
    )
].sort_values(["state_key", "city_key"])

# Unique customer city-state combinations
customer_locations = (
    customers.groupby(
        ["city_key", "state_key"],
        dropna=False
    )
    .agg(
        customer_city=("customer_city", "first"),
        customer_state=("customer_state", "first"),
        customer_records=("customer_id", "count")
    )
    .reset_index()
)

# Match against IBGE
matched = customer_locations.merge(
    ibge[
        [
            "city_key",
            "state_key",
            "ibge_municipality_id",
            "municipality_name",
            "state_abbreviation",
            "region_name"
        ]
    ],
    on=["city_key", "state_key"],
    how="left",
    indicator=True,
    validate="many_to_one"
)

matched["match_status"] = matched["_merge"].map({
    "both": "MATCHED",
    "left_only": "UNMATCHED"
})

# Save unmatched locations
unmatched = matched[
    matched["match_status"] == "UNMATCHED"
].copy()

unmatched = unmatched.sort_values(
    "customer_records",
    ascending=False
)

matched.to_csv(
    REPORT_DIR / "ibge_matching_all_locations.csv",
    index=False
)

unmatched.to_csv(
    REPORT_DIR / "ibge_unmatched_locations.csv",
    index=False
)

ibge_duplicates.to_csv(
    REPORT_DIR / "ibge_duplicate_normalized_keys.csv",
    index=False
)

# Calculate row-level matching
matched_rows = int(
    matched.loc[
        matched["match_status"] == "MATCHED",
        "customer_records"
    ].sum()
)

total_customers = len(customers)
unmatched_rows = total_customers - matched_rows

print("=" * 75)
print("OLIST - IBGE LOCATION MATCHING ANALYSIS")
print("=" * 75)

print(f"Total customer records       : {total_customers:,}")
print(f"Unique city-state locations : {len(customer_locations):,}")
print(f"Matched locations           : {(matched['match_status'] == 'MATCHED').sum():,}")
print(f"Unmatched locations         : {len(unmatched):,}")
print(f"Matched customer records    : {matched_rows:,}")
print(f"Unmatched customer records  : {unmatched_rows:,}")

percentage = (
    matched_rows / total_customers * 100
    if total_customers else 0
)

print(f"Row-level matching rate     : {percentage:.2f}%")

print("\nIBGE duplicate normalized keys:", len(ibge_duplicates))

print("\nTOP 20 UNMATCHED LOCATIONS")
if len(unmatched):
    print(
        unmatched[
            [
                "customer_city",
                "customer_state",
                "customer_records"
            ]
        ].head(20).to_string(index=False)
    )
else:
    print("No unmatched locations.")

print("\nReports saved:")
print(" - ibge_matching_all_locations.csv")
print(" - ibge_unmatched_locations.csv")
print(" - ibge_duplicate_normalized_keys.csv")

print("\nIBGE MATCHING ANALYSIS COMPLETED")
print("=" * 75)