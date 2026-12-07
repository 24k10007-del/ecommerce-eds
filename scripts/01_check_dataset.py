from pathlib import Path
import pandas as pd
import json

# Lokasi proyek
BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "raw" / "olist"
REPORT_DIR = BASE_DIR / "reports" / "data_quality"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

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

results = []

print("=" * 70)
print("OLIST DATASET INITIAL AUDIT")
print("=" * 70)

for filename in FILES:
    file_path = DATA_DIR / filename

    if not file_path.exists():
        print(f"\n[ERROR] File tidak ditemukan: {filename}")
        continue

    try:
        df = pd.read_csv(file_path, low_memory=False)

        result = {
            "file": filename,
            "row_count": int(len(df)),
            "column_count": int(len(df.columns)),
            "columns": list(df.columns),
            "data_types": {
                col: str(dtype)
                for col, dtype in df.dtypes.items()
            },
            "missing_values": {
                col: int(count)
                for col, count in df.isnull().sum().items()
            },
            "total_missing_values": int(df.isnull().sum().sum()),
            "duplicate_rows": int(df.duplicated().sum()),
        }

        results.append(result)

        print(f"\nDataset : {filename}")
        print(f"Rows    : {result['row_count']:,}")
        print(f"Columns : {result['column_count']}")
        print(f"Missing : {result['total_missing_values']:,}")
        print(f"Duplicate rows: {result['duplicate_rows']:,}")
        print("Column names:")
        print(", ".join(df.columns))

    except Exception as error:
        print(f"\n[ERROR] Gagal membaca {filename}: {error}")

# Simpan hasil audit
output_path = REPORT_DIR / "initial_dataset_audit.json"

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(results, file, indent=4, ensure_ascii=False)

print("\n" + "=" * 70)
print(f"Audit selesai. Hasil disimpan di: {output_path}")
print("=" * 70)