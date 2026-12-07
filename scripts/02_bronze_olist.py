from pathlib import Path
import shutil
import json
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parents[1]

SOURCE_DIR = BASE_DIR / "data" / "raw" / "olist"
BRONZE_DIR = BASE_DIR / "data" / "bronze" / "olist"

BRONZE_DIR.mkdir(parents=True, exist_ok=True)

FILES = [
    "olist_customers_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]

metadata = {
    "source": "Brazilian E-Commerce Public Dataset by Olist",
    "layer": "Bronze",
    "ingestion_timestamp": datetime.now(timezone.utc).isoformat(),
    "files": [],
}

print("=" * 65)
print("BRONZE LAYER - OLIST DATA INGESTION")
print("=" * 65)

for filename in FILES:
    source_file = SOURCE_DIR / filename
    target_file = BRONZE_DIR / filename

    if not source_file.exists():
        raise FileNotFoundError(f"File sumber tidak ditemukan: {source_file}")

    shutil.copy2(source_file, target_file)

    file_info = {
        "filename": filename,
        "source": str(source_file.relative_to(BASE_DIR)),
        "bronze_path": str(target_file.relative_to(BASE_DIR)),
        "size_bytes": target_file.stat().st_size,
    }

    metadata["files"].append(file_info)

    print(f"[SUCCESS] {filename}")
    print(f"          Size: {target_file.stat().st_size:,} bytes")

metadata_path = BRONZE_DIR / "ingestion_metadata.json"

with open(metadata_path, "w", encoding="utf-8") as file:
    json.dump(metadata, file, indent=4, ensure_ascii=False)

print("\n" + "=" * 65)
print(f"Total files ingested: {len(metadata['files'])}")
print(f"Metadata saved: {metadata_path}")
print("BRONZE INGESTION COMPLETED")
print("=" * 65)