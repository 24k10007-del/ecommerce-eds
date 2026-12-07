# E-Commerce Enterprise Data Integration and Analytics Platform

## 1. Deskripsi Proyek

Proyek ini merupakan implementasi Enterprise Data System (EDS) untuk mengintegrasikan data e-commerce dari beberapa sumber menjadi platform analitik terpusat.

Sumber data:
- Olist E-Commerce Dataset (8 file CSV).
- IBGE Municipalities Dataset (JSON).
- EPE Energy Efficiency Atlas 2025 (PDF).

Teknologi:
- Python 3.12
- Pandas dan NumPy
- PyArrow dan Apache Parquet
- PostgreSQL 16
- SQLAlchemy dan Psycopg
- Streamlit dan Plotly

## 2. Arsitektur Data

Proyek menggunakan tiga lapisan:

1. Bronze Layer: penyimpanan data hasil ingestion.
2. Silver Layer: pembersihan, transformasi, dan integrasi data.
3. Gold Layer: data agregasi untuk analisis bisnis.

Data Gold dimuat ke PostgreSQL dan digunakan oleh dashboard Streamlit.

## 3. Struktur Folder

```text
ecommerce/
├── dashboard/
│   └── app.py
├── data/
│   ├── raw/
│   │   ├── olist/
│   │   ├── ibge/
│   │   └── epe/
│   ├── bronze/
│   ├── silver/
│   └── gold/
├── database/
│   ├── 00_create_roles.sql
│   ├── 01_create_database.sql
│   └── 02_grant_permissions.sql
├── reports/
├── scripts/
├── .env.example
├── .gitignore
├── requirements.txt
├── requirements-lock.txt
└── README.md
```

## 4. Persyaratan Sistem

Lingkungan implementasi:
- Ubuntu 24.04 LTS melalui WSL.
- Python 3.12.3.
- PostgreSQL 16.
- pip.
- Browser untuk mengakses dashboard.

## 5. Instalasi dan Persiapan

### 5.1. Persiapan PostgreSQL

Pastikan PostgreSQL sudah terinstal dan berjalan.

```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo service postgresql start
psql --version
```

### 5.2. Membuat Role PostgreSQL

Jalankan dari direktori utama proyek:

```bash
sudo -u postgres psql -f database/00_create_roles.sql
```

Role yang dibuat:
- ecommerce_admin
- ecommerce_analyst
- ecommerce_management

Akun login:
- ecommerce_admin_user
- ecommerce_analyst_user
- ecommerce_management_user
- ecommerce_app

### 5.3. Membuat Database

```bash
sudo -u postgres psql -f database/01_create_database.sql
```

Konfigurasi database:
- Database: ecommerce_analytics
- Owner: ecommerce_app
- Encoding: UTF8

### 5.4. Mengatur Password PostgreSQL

Masuk ke PostgreSQL:

```bash
sudo -u postgres psql
```

Atur password masing-masing akun:

```text
\password ecommerce_app
\password ecommerce_admin_user
\password ecommerce_analyst_user
\password ecommerce_management_user
```

Keluar dari PostgreSQL:

```text
\q
```

Password dibuat sendiri oleh pengguna dan tidak disimpan dalam repository.

### 5.5. Membuat Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
python --version
```

### 5.6. Menginstal Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements-lock.txt
pip check
```

Hasil pemeriksaan yang diharapkan:

```text
No broken requirements found.
```

## 6. Konfigurasi Koneksi Database

### 6.1. Membuat File Environment

Salin file konfigurasi contoh:

```bash
cp .env.example .env
```

Buka file `.env` menggunakan VS Code, kemudian sesuaikan konfigurasi berikut:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=ecommerce_analytics
DB_USER=ecommerce_app
DB_PASSWORD=password_ecommerce_app
```

Ganti `password_ecommerce_app` dengan password yang telah dibuat pada PostgreSQL.

File `.env` berisi informasi sensitif dan tidak disertakan dalam repository.

## 7. Menjalankan Data Pipeline

Pastikan:
- Virtual environment sudah aktif.
- PostgreSQL sudah berjalan.
- Database `ecommerce_analytics` sudah dibuat.
- File `.env` sudah dikonfigurasi.
- Seluruh dataset tersedia di dalam folder `data/raw/`.

Jalankan seluruh script secara berurutan dari direktori utama proyek.

```bash
python scripts/01_check_dataset.py
python scripts/02_bronze_olist.py
python scripts/03_bronze_ibge.py
python scripts/04_bronze_epe.py
python scripts/05_inspect_epe_pdf.py
python scripts/06_extract_epe_benchmark.py
python scripts/07_silver_ibge.py
python scripts/08_silver_olist.py
python scripts/09_validate_data_quality.py
python scripts/10_inspect_payment_anomalies.py
python scripts/11_validate_completeness.py
python scripts/12_validate_temporal_consistency.py
python scripts/13_inspect_temporal_anomalies.py
python scripts/14_analyze_temporal_anomalies.py
python scripts/15_analyze_ibge_matching.py
python scripts/16_inspect_unmatched_locations.py
python scripts/17_integrate_customers_ibge.py
python scripts/18_gold_layer.py
python scripts/19_load_gold_postgres.py
python scripts/20_complete_proposal_gaps.py
python scripts/21_load_operational_entities.py
```

Jalankan setiap script sampai selesai dan pastikan tidak terdapat error sebelum melanjutkan ke script berikutnya.

### 7.1. Memberikan Hak Akses Database

Setelah seluruh tabel berhasil dibuat dan dimuat, jalankan:

```bash
sudo -u postgres psql -d ecommerce_analytics -f database/02_grant_permissions.sql
```

Script tersebut mengatur hak akses untuk role administrator, analyst, management, dan aplikasi.

## 8. Validasi Hasil Implementasi

Hasil berikut merupakan hasil referensi dari implementasi proyek.

### 8.1. Hasil Data Pipeline

| Komponen | Hasil |
|---|---:|
| Customers | 99.441 |
| Sellers | 3.095 |
| Products | 32.951 |
| Orders | 99.441 |
| Order Items | 112.650 |
| Payments | 103.886 |
| Reviews | 99.224 |
| IBGE Municipalities | 5.571 |
| Gold Sales Daily | 2.155 |
| Gold Product Performance | 32.951 |
| Gold Customer Satisfaction | 48 |

### 8.2. Hasil Database

Database yang digunakan:

- Database: `ecommerce_analytics`
- Jumlah tabel: 14
- Total record: 591.495

### 8.3. Hasil Data Quality

Hasil validasi data quality:

- Total pemeriksaan: 18.
- PASS: 17.
- FAIL: 0.
- REVIEW: 1.

Anomali yang memerlukan review tetap dipertahankan sebagai bagian dari hasil pemeriksaan data.

### 8.4. Hasil Integrasi Data

Integrasi data pelanggan dengan referensi wilayah IBGE menghasilkan:

- Total pelanggan: 99.441.
- Data lokasi berhasil dicocokkan: 98.833.
- Data lokasi belum cocok: 608.
- Tingkat pencocokan: 99,39%.

## 9. Menjalankan Dashboard

Pastikan seluruh proses pipeline dan pemuatan database sudah selesai.

Jalankan perintah:

```bash
streamlit run dashboard/app.py
```

Dashboard dapat diakses melalui browser pada alamat:

```text
http://localhost:8501
```

Dashboard menyediakan beberapa bagian analisis:

1. Sales Analytics.
2. Product Analytics.
3. Customer Satisfaction.
4. Market Benchmark.
5. Review Comment Analysis.

## 10. Catatan Replikasi

Untuk mendapatkan hasil yang konsisten:

1. Gunakan dataset yang disertakan dalam folder `data/raw/`.
2. Gunakan versi Python dan dependencies sesuai konfigurasi proyek.
3. Gunakan PostgreSQL dengan database dan konfigurasi yang sesuai.
4. Jalankan seluruh script pipeline sesuai urutan.
5. Pastikan setiap proses selesai tanpa error.
6. Jalankan dashboard setelah data berhasil dimuat.

Hasil implementasi dapat dibandingkan dengan jumlah record dan hasil validasi yang tercantum pada bagian 8.