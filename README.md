# CDSS Keamanan Resep berbasis Ontologi

Proyek akhir mata kuliah *Knowledge-Based System Engineering*.

| NRP | Nama | Tanggung jawab |
|---|---|---|
| 5025241115 | Royan Habibi Alfatih | Ontologi, sumber pengetahuan |
| 5025241111 | Hanif Aqil Janardana | Backend, aturan, alternatif |
| 5025241106 | Joaquin Fairuz Nawfal Ismono | UI, kasus uji, evaluasi |

Sistem ini adalah *Clinical Decision Support System* (CDSS) untuk memeriksa keamanan resep. Sistem mencocokkan obat yang diresepkan dengan kondisi pasien, eGFR, dan ALT, lalu memberi peringatan dengan tiga tingkat: CONTRAINDICATED, WARNING, atau INFO. Untuk obat yang bermasalah, sistem menyarankan alternatif dari kelompok terapi yang sama. Sistem ini dibuat untuk tujuan pembelajaran, sehingga hasilnya tidak bisa dipakai untuk keputusan klinis nyata.

## Representasi pengetahuan
- **Ontologi OWL 2 DL** (Turtle) di `ontology/cdss.ttl`. Isinya:
  - 20 obat dengan kode RxNorm
  - 7 kondisi dengan kode MONDO
  - eGFR dan ALT dengan kode LOINC
  - hierarki kelas obat
- **9 aturan klinis (R1–R9)**, dijalankan sebagai SPARQL UPDATE. Setiap aturan punya sumber berupa label obat DailyMed, KDIGO 2024, atau Lapi et al. (BMJ 2013). Rinciannya ada di `docs/traceability.md`.
- **Reasoner HermiT** (di Protégé) dipakai untuk memeriksa konsistensi dan inferensi subkelas.

## Struktur repo
```
cdss-kbse/
├── README.md
├── requirements.txt                   # dependensi Python
├── .gitignore
├── ontology/                          # basis pengetahuan (A)
│   ├── cdss.ttl                       # ontologi utama: kelas, obat, kondisi, aturan R1–R9
│   ├── demo-patients.ttl              # 4 pasien demo (data saja, tanpa kelas/aturan)
│   ├── cdss-protege.ttl               # gabungan keduanya (hasil generate), buka ini di Protégé
│   └── snap-demo-queries.md           # query SNAP SPARQL S1–S5 dan hasil yang diharapkan
├── app/                               # backend (B)
│   ├── main.py                        # endpoint FastAPI
│   ├── store.py                       # memuat ontologi ke rdflib, menjalankan query/update
│   ├── rules.py                       # aturan R1–R9 sebagai SPARQL UPDATE
│   ├── alternatives.py                # simulasi substitusi obat
│   ├── checks.py                      # pengecekan data yang hilang
│   └── static/                        # antarmuka web HTML/JS (C)
├── tests/                             # kasus uji (C)
│   ├── cases.json                     # kasus uji berlabel
│   └── test_api.py                    # pytest terhadap endpoint
├── evaluation/                        # evaluasi (C)
│   ├── evaluate.py                    # menghitung metrik dari kasus uji
│   └── results.md                     # hasil evaluasi
└── docs/
    ├── competency-questions.md        # CQ1–CQ9 dan query SPARQL-nya
    ├── traceability.md                # sumber dan bukti untuk tiap aturan
    ├── img/                           # diagram dan tangkapan layar
    └── laporan.pdf                    # laporan akhir
```
Folder `app/`, `tests/`, dan `evaluation/` masih kerangka (**menunggu backend/frontend**).

## Membuka ontologi di Protégé
1. Buka `ontology/cdss-protege.ttl`.
2. Pilih reasoner HermiT, lalu klik **Start reasoner**.
3. Buka tab SNAP SPARQL dan jalankan query dari `ontology/snap-demo-queries.md`.

## Menjalankan aplikasi
### Windows PowerShell
```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app --reload
```

### Linux/macOS
```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app --reload
```

Buka `http://localhost:8000`. Endpoint utama:
`POST /api/evaluate`, `GET /api/catalog`, `GET /api/rules`, dan
`POST /api/sparql`. Mesin sungguhan adalah default. Untuk menjalankan
skenario dummy sebagai acuan, set `CDSS_DUMMY=1` sebelum memulai server.

## Menjalankan tes dan evaluasi
```bash
pytest -q
python tools/measure_latency.py
```

Tes backend tersedia di `tests/backend`. Tes milik Peran C dilewati atau gagal
hingga berkas `tests/test_api.py` tersedia; tes klinis pada dummy tidak
mewakili mesin aturan asli.

## Demo
**Menunggu frontend.** (tautan video)
