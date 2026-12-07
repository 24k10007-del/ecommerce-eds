from pathlib import Path
import json
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_FILE = BASE_DIR / "data/bronze/ibge/municipios.json"
OUTPUT_DIR = BASE_DIR / "data/silver/ibge"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

with open(INPUT_FILE, "r", encoding="utf-8") as file:
    municipalities = json.load(file)

records = []

for municipality in municipalities:
    microregion = municipality.get("microrregiao") or {}
    mesoregion = microregion.get("mesorregiao") or {}
    immediate_region = municipality.get("regiao-imediata") or {}
    intermediate_region = immediate_region.get("regiao-intermediaria") or {}
    state = intermediate_region.get("UF") or {}

    records.append({
        "ibge_municipality_id": municipality.get("id"),
        "municipality_name": municipality.get("nome"),
        "microregion_name": microregion.get("nome"),
        "mesoregion_name": mesoregion.get("nome"),
        "immediate_region_name": immediate_region.get("nome"),
        "intermediate_region_name": intermediate_region.get("nome"),
        "state_id": state.get("id"),
        "state_name": state.get("nome"),
        "state_abbreviation": state.get("sigla"),
        "region_name": (state.get("regiao") or {}).get("nome"),
    })

df = pd.DataFrame(records)

# Validasi struktur dan identitas wilayah
assert not df.empty
assert df["ibge_municipality_id"].notna().all()
assert df["municipality_name"].notna().all()
assert df["ibge_municipality_id"].is_unique

output_file = OUTPUT_DIR / "ibge_municipalities.csv"
df.to_csv(output_file, index=False)

print("=" * 65)
print("IBGE SILVER TRANSFORMATION")
print("=" * 65)
print(f"Total municipalities : {len(df):,}")
print(f"Unique municipality IDs: {df['ibge_municipality_id'].nunique():,}")
print(f"Missing municipality names: {df['municipality_name'].isna().sum()}")
print(f"Missing state abbreviations: {df['state_abbreviation'].isna().sum()}")
print(f"Output: {output_file}")
print("\nPreview:")
print(df.head().to_string(index=False))
print("\nIBGE SILVER TRANSFORMATION COMPLETED")