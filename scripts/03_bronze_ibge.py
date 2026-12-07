from pathlib import Path
from datetime import datetime, timezone
import json
import shutil

BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw" / "ibge"
BRONZE_DIR = BASE_DIR / "data" / "bronze" / "ibge"

RAW_DIR.mkdir(parents=True, exist_ok=True)
BRONZE_DIR.mkdir(parents=True, exist_ok=True)

filename = "municipios.json"
raw_file = RAW_DIR / filename
bronze_file = BRONZE_DIR / filename

print("=" * 65)
print("IBGE - BRONZE INGESTION")
print("=" * 65)

if not raw_file.exists():
    raise FileNotFoundError(f"Dataset IBGE tidak ditemukan: {raw_file}")

with open(raw_file, "r", encoding="utf-8") as file:
    municipalities = json.load(file)

if not isinstance(municipalities, list) or not municipalities:
    raise ValueError("Dataset IBGE kosong atau format tidak sesuai.")

shutil.copy2(raw_file, bronze_file)

metadata = {
    "source": "IBGE Localities API",
    "source_file": str(raw_file.relative_to(BASE_DIR)),
    "bronze_file": str(bronze_file.relative_to(BASE_DIR)),
    "ingestion_method": "local_dataset_copy",
    "ingestion_timestamp": datetime.now(timezone.utc).isoformat(),
    "record_count": len(municipalities),
    "size_bytes": bronze_file.stat().st_size
}

metadata_file = BRONZE_DIR / "ingestion_metadata.json"

with open(metadata_file, "w", encoding="utf-8") as file:
    json.dump(metadata, file, ensure_ascii=False, indent=4)

print(f"Total records : {len(municipalities):,}")
print(f"Raw file      : {raw_file}")
print(f"Bronze file   : {bronze_file}")
print(f"Metadata      : {metadata_file}")
print("IBGE INGESTION COMPLETED")