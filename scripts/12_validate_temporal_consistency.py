from pathlib import Path
import pandas as pd
import json

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "silver" / "olist"
REPORT_DIR = BASE_DIR / "reports" / "data_quality"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

orders = pd.read_parquet(DATA_DIR / "orders.parquet")

results = []

def add_check(check_name, total_records, invalid_records, description):
    status = "PASS" if invalid_records == 0 else "REVIEW"

    results.append({
        "check_name": check_name,
        "total_records": int(total_records),
        "invalid_records": int(invalid_records),
        "status": status,
        "description": description
    })


missing_purchase = orders["order_purchase_timestamp"].isna().sum()

add_check(
    "Purchase timestamp completeness",
    len(orders),
    missing_purchase,
    "Memeriksa kelengkapan waktu pembelian."
)


mask = (
    orders["order_approved_at"].notna()
    & orders["order_purchase_timestamp"].notna()
    & (
        orders["order_approved_at"]
        < orders["order_purchase_timestamp"]
    )
)

add_check(
    "Approval before purchase",
    len(orders),
    mask.sum(),
    "Memeriksa apakah persetujuan terjadi sebelum pembelian."
)


mask = (
    orders["order_delivered_carrier_date"].notna()
    & orders["order_purchase_timestamp"].notna()
    & (
        orders["order_delivered_carrier_date"]
        < orders["order_purchase_timestamp"]
    )
)

add_check(
    "Carrier date before purchase",
    len(orders),
    mask.sum(),
    "Memeriksa apakah tanggal penyerahan ke kurir mendahului pembelian."
)


mask = (
    orders["order_delivered_customer_date"].notna()
    & orders["order_delivered_carrier_date"].notna()
    & (
        orders["order_delivered_customer_date"]
        < orders["order_delivered_carrier_date"]
    )
)

add_check(
    "Customer delivery before carrier handover",
    len(orders),
    mask.sum(),
    "Memeriksa urutan tanggal penyerahan kurir dan penerimaan pelanggan."
)


delivered_orders = orders[
    orders["order_status"] == "delivered"
]

missing_delivery = delivered_orders[
    delivered_orders["order_delivered_customer_date"].isna()
]

add_check(
    "Delivered orders missing delivery timestamp",
    len(delivered_orders),
    len(missing_delivery),
    "Memeriksa kelengkapan tanggal penerimaan pada pesanan delivered."
)

# Simpan laporan
report = pd.DataFrame(results)

csv_path = REPORT_DIR / "temporal_consistency_validation.csv"
json_path = REPORT_DIR / "temporal_consistency_validation.json"

report.to_csv(csv_path, index=False)

summary = {
    "validation": "Temporal Consistency Validation",
    "total_checks": len(results),
    "pass": int((report["status"] == "PASS").sum()),
    "review": int((report["status"] == "REVIEW").sum()),
    "total_orders": int(len(orders)),
    "results": results
}

with open(json_path, "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=4, ensure_ascii=False)

print("=" * 75)
print("OLIST TEMPORAL CONSISTENCY VALIDATION")
print("=" * 75)

print(report.to_string(index=False))

print("\n" + "=" * 75)
print("VALIDATION SUMMARY")
print("=" * 75)
print(f"Total orders : {len(orders):,}")
print(f"Total checks : {len(results)}")
print(f"PASS         : {summary['pass']}")
print(f"REVIEW       : {summary['review']}")
print(f"CSV report   : {csv_path}")
print(f"JSON report  : {json_path}")

print("\nTEMPORAL VALIDATION COMPLETED")
print("=" * 75)