from pathlib import Path
import pandas as pd
import json

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data" / "silver" / "olist"
REPORT_DIR = BASE_DIR / "reports" / "data_quality"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

TABLES = [
    "customers",
    "orders",
    "order_items",
    "payments",
    "reviews",
    "products",
    "sellers",
    "category_translation",
]

results = []

print("=" * 75)
print("OLIST DATA COMPLETENESS VALIDATION")
print("=" * 75)

for table_name in TABLES:
    file_path = DATA_DIR / f"{table_name}.parquet"

    if not file_path.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {file_path}")

    df = pd.read_parquet(file_path)

    total_rows = len(df)

    for column in df.columns:
        missing_count = int(df[column].isna().sum())
        complete_count = total_rows - missing_count

        completeness = (
            (complete_count / total_rows) * 100
            if total_rows > 0 else 0
        )

        results.append({
            "table": table_name,
            "column": column,
            "total_records": total_rows,
            "complete_records": complete_count,
            "missing_records": missing_count,
            "completeness_percentage": round(completeness, 2),
        })

    print(f"\nTable: {table_name}")
    print(f"Total records: {total_rows:,}")
    print(f"Total columns: {len(df.columns)}")
    print(f"Missing values: {int(df.isna().sum().sum()):,}")

# Buat laporan detail per kolom
report = pd.DataFrame(results)

csv_file = REPORT_DIR / "completeness_by_column.csv"
report.to_csv(csv_file, index=False)

# Buat ringkasan per tabel
summary = (
    report.groupby("table", as_index=False)
    .agg(
        total_columns=("column", "count"),
        total_records=("total_records", "first"),
        total_missing=("missing_records", "sum"),
        average_completeness=("completeness_percentage", "mean"),
    )
)

summary["average_completeness"] = (
    summary["average_completeness"].round(2)
)

summary_file = REPORT_DIR / "completeness_summary.csv"
summary.to_csv(summary_file, index=False)

# Simpan hasil format JSON
json_file = REPORT_DIR / "completeness_validation.json"

with open(json_file, "w", encoding="utf-8") as file:
    json.dump(
        {
            "validation": "Completeness",
            "tables_processed": len(TABLES),
            "total_columns_checked": len(report),
            "summary": summary.to_dict(orient="records"),
            "details": results,
        },
        file,
        indent=4,
        ensure_ascii=False,
    )

print("\n" + "=" * 75)
print("COMPLETENESS SUMMARY")
print("=" * 75)

print(summary.to_string(index=False))

print("\n" + "=" * 75)
print(f"Tables processed : {len(TABLES)}")
print(f"Columns checked  : {len(report)}")
print(f"Detail CSV       : {csv_file}")
print(f"Summary CSV      : {summary_file}")
print(f"JSON report      : {json_file}")
print("COMPLETENESS VALIDATION COMPLETED")
print("=" * 75)