from pathlib import Path
import pymupdf
import re
import json

BASE_DIR = Path(__file__).resolve().parents[1]

PDF_FILE = (
    BASE_DIR / "data" / "bronze" / "epe"
    / "atlas_eficiencia_energetica_brasil_2025.pdf"
)

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

if not PDF_FILE.exists():
    raise FileNotFoundError(f"PDF tidak ditemukan: {PDF_FILE}")

KEYWORDS = [
    "e-commerce",
    "ecommerce",
    "comércio eletrônico",
    "comercio eletronico",
    "online shopping",
    "vendas online",
]

print("=" * 70)
print("EPE PDF CONTENT INSPECTION")
print("=" * 70)

document = pymupdf.open(PDF_FILE)

all_text = []
matches = []

for page_number, page in enumerate(document, start=1):
    page_text = page.get_text("text")
    all_text.append(f"\n--- PAGE {page_number} ---\n{page_text}")

    normalized_text = page_text.casefold()

    found_keywords = [
        keyword for keyword in KEYWORDS
        if keyword.casefold() in normalized_text
    ]

    if found_keywords:
        matches.append({
            "page": page_number,
            "keywords": found_keywords,
            "text": page_text[:2500],
        })

# Simpan seluruh teks hasil ekstrak
full_text_file = REPORT_DIR / "epe_extracted_text.txt"
full_text_file.write_text(
    "\n".join(all_text),
    encoding="utf-8"
)

# Simpan halaman yang mengandung kata kunci
match_file = REPORT_DIR / "epe_keyword_matches.json"

with open(match_file, "w", encoding="utf-8") as file:
    json.dump(matches, file, ensure_ascii=False, indent=4)

print(f"PDF pages       : {len(document)}")
print(f"Matching pages  : {len(matches)}")

for match in matches:
    print("\n" + "-" * 70)
    print(f"PAGE: {match['page']}")
    print(f"KEYWORDS: {', '.join(match['keywords'])}")
    print(match["text"][:1000])

print("\n" + "=" * 70)
print(f"Full text : {full_text_file}")
print(f"Matches   : {match_file}")
print("PDF INSPECTION COMPLETED")
print("=" * 70)

document.close()