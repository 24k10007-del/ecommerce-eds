from pathlib import Path
import pandas as pd
import unicodedata
import re
from difflib import get_close_matches

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "silver"
REPORT_DIR = BASE_DIR / "reports" / "data_quality"

unmatched = pd.read_csv(
    REPORT_DIR / "ibge_unmatched_locations.csv"
)

ibge = pd.read_csv(
    DATA_DIR / "ibge" / "ibge_municipalities.csv"
)

def normalize_text(value):
    value = str(value).strip().lower()
    value = unicodedata.normalize("NFKD", value)
    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()

ibge["city_key"] = ibge["municipality_name"].apply(
    normalize_text
)

results = []

for _, row in unmatched.iterrows():
    city = normalize_text(row["customer_city"])
    state = row["customer_state"]

    candidates = ibge[
        ibge["state_abbreviation"] == state
    ]["city_key"].dropna().unique().tolist()

    suggestions = get_close_matches(
        city,
        candidates,
        n=3,
        cutoff=0.75
    )

    results.append({
        "customer_city": row["customer_city"],
        "customer_state": state,
        "customer_records": row["customer_records"],
        "suggested_ibge_names": " | ".join(suggestions)
    })

result_df = pd.DataFrame(results)

output_path = REPORT_DIR / "ibge_unmatched_suggestions.csv"
result_df.to_csv(output_path, index=False)

print("=" * 75)
print("UNMATCHED LOCATION SUGGESTION ANALYSIS")
print("=" * 75)

print(f"Unmatched locations: {len(result_df)}")
print("\nTOP 30 SUGGESTIONS")

print(
    result_df.head(30).to_string(index=False)
)

print("\nReport saved:", output_path)
print("\nANALYSIS COMPLETED")
print("=" * 75)