from pathlib import Path
import pandas as pd
import json

BASE_DIR = Path(__file__).resolve().parents[1]

OUTPUT_DIR = BASE_DIR / "data" / "silver" / "epe"
REPORT_DIR = BASE_DIR / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

benchmark_data = [
    {
        "indicator": "E-commerce share in traditional retail",
        "value": 9.03,
        "unit": "percent",
        "year": 2024,
        "geography": "Brazil",
        "source_page": 47,
        "original_source": "ABComm (2025)"
    },
    {
        "indicator": "Southeast share of e-commerce sales",
        "value": 56.0,
        "unit": "percent",
        "year": 2024,
        "geography": "Southeast Brazil",
        "source_page": 47,
        "original_source": "ABComm (2025)"
    },
    {
        "indicator": "Internet sales share",
        "value": 32.0,
        "unit": "percent",
        "year": 2024,
        "geography": "Sao Paulo",
        "source_page": 47,
        "original_source": "ABComm (2025)"
    },
    {
        "indicator": "Internet sales share",
        "value": 11.8,
        "unit": "percent",
        "year": 2024,
        "geography": "Minas Gerais",
        "source_page": 47,
        "original_source": "ABComm (2025)"
    },
    {
        "indicator": "Internet sales share",
        "value": 9.0,
        "unit": "percent",
        "year": 2024,
        "geography": "Rio de Janeiro",
        "source_page": 47,
        "original_source": "ABComm (2025)"
    }
]

df = pd.DataFrame(benchmark_data)

# Validasi dasar
assert df["indicator"].notna().all()
assert df["value"].notna().all()
assert df["source_page"].eq(47).all()

output_file = OUTPUT_DIR / "epe_ecommerce_benchmarks.csv"

df.to_csv(output_file, index=False)

metadata = {
    "source": "EPE Atlas of Energy Efficiency Brazil 2025",
    "source_page": 47,
    "referenced_source": "ABComm (2025)",
    "record_count": len(df),
    "output_file": str(output_file.relative_to(BASE_DIR)),
    "note": (
        "External market benchmarks. "
        "Not calculated from Olist transaction records."
    )
}

metadata_file = OUTPUT_DIR / "benchmark_metadata.json"

with open(metadata_file, "w", encoding="utf-8") as file:
    json.dump(metadata, file, indent=4, ensure_ascii=False)

print("=" * 65)
print("EPE BENCHMARK EXTRACTION")
print("=" * 65)
print(df.to_string(index=False))
print(f"\nRecords saved: {len(df)}")
print(f"Output: {output_file}")
print("EPE BENCHMARK EXTRACTION COMPLETED")