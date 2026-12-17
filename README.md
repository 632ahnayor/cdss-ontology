# CDSS Ontology Backend

Backend dummy FastAPI untuk prototipe Clinical Decision Support System.
`POST /api/evaluate` saat ini mengembalikan respons contoh dan belum menjalankan
inferensi. Mesin aturan akan ditambahkan pada tugas berikutnya.

## Persyaratan

- Python 3.11 atau lebih baru
- Windows, Linux, atau macOS

## Instalasi dan menjalankan

### Windows (PowerShell)

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app --reload
```

### Linux atau macOS

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app --reload
```

Buka `http://localhost:8000`. Untuk mengakses dari perangkat lain pada jaringan
sama, jalankan `uvicorn app.main:app --reload --host 0.0.0.0`.

## Endpoint

- `POST /api/evaluate` - evaluasi dummy berdasarkan skenario contoh
- `GET /api/catalog` - katalog obat dan kondisi dummy
- `GET /api/rules` - daftar aturan R1-R8
- `POST /api/sparql` - query SPARQL SELECT atau ASK
- `GET /` - UI statis bila tersedia, atau halaman backend dummy

## Pengujian

```bash
pytest -q tests/backend
pytest -q
```