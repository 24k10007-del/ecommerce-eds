from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "silver" / "olist"
REPORT_DIR = BASE_DIR / "reports" / "data_quality"

orders = pd.read_parquet(DATA_DIR / "orders.parquet")

# Anomaly 1: Carrier before purchase
carrier = orders[
    orders["order_delivered_carrier_date"].notna()
    & orders["order_purchase_timestamp"].notna()
    & (
        orders["order_delivered_carrier_date"]
        < orders["order_purchase_timestamp"]
    )
].copy()

carrier["difference_hours"] = (
    orders.loc[carrier.index, "order_purchase_timestamp"]
    - carrier["order_delivered_carrier_date"]
).dt.total_seconds() / 3600

# Anomaly 2: Customer delivery before carrier
delivery = orders[
    orders["order_delivered_customer_date"].notna()
    & orders["order_delivered_carrier_date"].notna()
    & (
        orders["order_delivered_customer_date"]
        < orders["order_delivered_carrier_date"]
    )
].copy()

delivery["difference_hours"] = (
    delivery["order_delivered_carrier_date"]
    - delivery["order_delivered_customer_date"]
).dt.total_seconds() / 3600

# Anomaly 3: Delivered but missing customer delivery date
missing_delivery = orders[
    (orders["order_status"] == "delivered")
    & orders["order_delivered_customer_date"].isna()
].copy()

print("=" * 75)
print("TEMPORAL ANOMALY DISTRIBUTION ANALYSIS")
print("=" * 75)

print("\n1. Carrier before purchase - by order status")
print(carrier["order_status"].value_counts().to_string())

print("\nDifference in hours:")
print(carrier["difference_hours"].describe().round(2).to_string())

print("\n2. Customer delivery before carrier - by order status")
print(delivery["order_status"].value_counts().to_string())

print("\nDifference in hours:")
print(delivery["difference_hours"].describe().round(2).to_string())

print("\n3. Delivered orders missing delivery date")
print(missing_delivery["order_status"].value_counts().to_string())

# Save summary
summary = pd.DataFrame([
    {
        "anomaly": "Carrier before purchase",
        "records": len(carrier),
        "average_difference_hours": carrier["difference_hours"].mean(),
        "maximum_difference_hours": carrier["difference_hours"].max()
    },
    {
        "anomaly": "Customer delivery before carrier",
        "records": len(delivery),
        "average_difference_hours": delivery["difference_hours"].mean(),
        "maximum_difference_hours": delivery["difference_hours"].max()
    },
    {
        "anomaly": "Delivered missing customer delivery date",
        "records": len(missing_delivery),
        "average_difference_hours": None,
        "maximum_difference_hours": None
    }
])

output_path = REPORT_DIR / "temporal_anomaly_analysis.csv"
summary.to_csv(output_path, index=False)

print("\nSummary report:", output_path)
print("\n" + summary.to_string(index=False))
print("\nTEMPORAL ANOMALY ANALYSIS COMPLETED")
print("=" * 75)