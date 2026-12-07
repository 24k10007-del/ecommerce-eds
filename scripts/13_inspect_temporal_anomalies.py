from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "silver" / "olist"
REPORT_DIR = BASE_DIR / "reports" / "data_quality"

orders = pd.read_parquet(DATA_DIR / "orders.parquet")

date_columns = [
    "order_id",
    "order_status",
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]

# Anomaly 1: Carrier date before purchase
carrier_anomalies = orders[
    orders["order_delivered_carrier_date"].notna()
    & orders["order_purchase_timestamp"].notna()
    & (
        orders["order_delivered_carrier_date"]
        < orders["order_purchase_timestamp"]
    )
][date_columns].copy()

# Anomaly 2: Customer delivery before carrier handover
delivery_anomalies = orders[
    orders["order_delivered_customer_date"].notna()
    & orders["order_delivered_carrier_date"].notna()
    & (
        orders["order_delivered_customer_date"]
        < orders["order_delivered_carrier_date"]
    )
][date_columns].copy()

# Anomaly 3: Delivered status but missing delivery date
missing_delivery = orders[
    (orders["order_status"] == "delivered")
    & orders["order_delivered_customer_date"].isna()
][date_columns].copy()

# Save investigation records
carrier_anomalies.to_csv(
    REPORT_DIR / "temporal_anomaly_carrier_before_purchase.csv",
    index=False
)

delivery_anomalies.to_csv(
    REPORT_DIR / "temporal_anomaly_delivery_before_carrier.csv",
    index=False
)

missing_delivery.to_csv(
    REPORT_DIR / "temporal_anomaly_delivered_missing_date.csv",
    index=False
)

print("=" * 75)
print("TEMPORAL ANOMALY INVESTIGATION")
print("=" * 75)

print("\n1. Carrier date before purchase")
print(f"Total: {len(carrier_anomalies)}")
print(carrier_anomalies.head(10).to_string(index=False))

print("\n2. Customer delivery before carrier handover")
print(f"Total: {len(delivery_anomalies)}")
print(delivery_anomalies.head(10).to_string(index=False))

print("\n3. Delivered orders missing delivery date")
print(f"Total: {len(missing_delivery)}")
print(missing_delivery.to_string(index=False))

print("\nInvestigation reports saved.")
print("=" * 75)