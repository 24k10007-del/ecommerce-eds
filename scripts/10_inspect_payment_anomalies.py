from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]

PAYMENT_FILE = (
    BASE_DIR / "data" / "silver" / "olist"
    / "payments.parquet"
)

OUTPUT_DIR = BASE_DIR / "reports" / "data_quality"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_parquet(PAYMENT_FILE)

# Cari pembayaran bernilai nol atau negatif
anomalies = df[df["payment_value"] <= 0].copy()

print("=" * 70)
print("PAYMENT VALUE ANOMALY INVESTIGATION")
print("=" * 70)

print(f"Total anomalous records: {len(anomalies)}")

print("\nPayment value distribution:")
print(anomalies["payment_value"].value_counts().sort_index())

print("\nPayment type distribution:")
print(anomalies["payment_type"].value_counts(dropna=False))

print("\nAffected payment records:")
print(
    anomalies[
        [
            "order_id",
            "payment_sequential",
            "payment_type",
            "payment_installments",
            "payment_value",
        ]
    ].to_string(index=False)
)

output_file = OUTPUT_DIR / "payment_value_anomalies.csv"
anomalies.to_csv(output_file, index=False)

print(f"\nInvestigation report: {output_file}")
print("INVESTIGATION COMPLETED")
print("=" * 70)