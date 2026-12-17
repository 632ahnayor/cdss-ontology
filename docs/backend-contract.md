# Kontrak Backend Dummy

## POST /api/evaluate

Request:

```json
{"conditions":["CKD","T2DM"],"drugs":["Metformin"],"egfr":22.0,"alt":null}
```

- `conditions` wajib ada dan boleh berupa daftar kosong.
- `drugs` minimal satu.
- `egfr` dan `alt` berupa angka >= 0 atau `null`.
- Duplikat ID dihitung sekali.
- Status: `UNSAFE`, `CAUTION`, atau `SAFE`.
- Alert diurutkan berdasarkan severity menurun, lalu nomor aturan menaik.
- `remaining_alerts` bersifat opsional tambahan pada alternatif.
- Respons dummy selalu memiliki header `X-CDSS-Dummy: true`.
- Respons yang tidak cocok skenario memiliki header tambahan
  `X-CDSS-Dummy-Match: unmatched`.
- Data lab kosong dilaporkan sebagai `"egfr"` atau `"alt"` dalam `missing_data`.

Kesalahan ID obat atau kondisi memakai HTTP 422 dengan detail:

```json
{"detail":{"message":"Terdapat ID obat atau kondisi yang tidak dikenal","unknown_drugs":[],"unknown_conditions":[]}}
```

## GET /api/catalog

Mengembalikan katalog obat dan kondisi dummy.

## GET /api/rules

Mengembalikan R1-R8 beserta title, severity, description, dan source.

## POST /api/sparql

Body:

```json
{"query":"SELECT ?s WHERE { ?s a :Metformin }"}
```

Hanya query SELECT dan ASK yang diterima. UPDATE, INSERT, DELETE, CONSTRUCT,
DESCRIBE, dan query gagal parse ditolak HTTP 4xx.

- SELECT: `{"vars":["s"],"rows":[{"s":"nilai"}]}`
- ASK: `{"boolean":true}`
- Nilai maksimum 1000 baris.
- IRI dalam namespace ontologi disingkat ke nama lokal.

## MISSING_DATA_ONLY_STATUS

Skema dummy menetapkan status untuk kasus hanya ada data lab yang kurang sebagai
`SAFE`. Field ini dapat disesuaikan pada implementasi mesin aturan berikutnya.
