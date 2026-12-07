from pathlib import Path
from datetime import datetime, timezone
import json
import shutil

BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw" / "epe"
BRONZE_DIR = BASE_DIR / "data" / "bronze" / "epe"

RAW_DIR.mkdir(parents=True, exist_ok=True)
BRONZE_DIR.mkdir(parents=True, exist_ok=True)

filename = "atlas_eficiencia_energetica_brasil_2025.pdf"

raw_file = RAW_DIR / filename
bronze_file = BRONZE_DIR / filename

print("=" * 65)
print("EPE PDF - BRONZE INGESTION")
print("=" * 65)

if not raw_file.exists():
    raise FileNotFoundError(f"Dataset EPE tidak ditemukan: {raw_file}")

if not raw_file.read_bytes().startswith(b"%PDF-"):
    raise ValueError("Dataset EPE bukan dokumen PDF yang valid.")

shutil.copy2(raw_file, bronze_file)

metadata = {
    "source": "EPE Atlas of Energy Efficiency Brazil 2025",
    "source_file": str(raw_file.relative_to(BASE_DIR)),
    "bronze_file": str(bronze_file.relative_to(BASE_DIR)),
    "ingestion_method": "local_dataset_copy",
    "ingestion_timestamp": datetime.now(timezone.utc).isoformat(),
    "filename": filename,
    "size_bytes": bronze_file.stat().st_size
}

metadata_file = BRONZE_DIR / "ingestion_metadata.json"

with open(metadata_file, "w", encoding="utf-8") as file:
    json.dump(metadata, file, ensure_ascii=False, indent=4)

print(f"File Size   : {bronze_file.stat().st_size:,} bytes")
print(f"Raw File    : {raw_file}")
print(f"Bronze File : {bronze_file}")
print(f"Metadata    : {metadata_file}")
print("EPE INGESTION COMPLETED")