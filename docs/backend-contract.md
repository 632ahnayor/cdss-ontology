# Kontrak Backend CDSS

Backend membaca ontologi `ontology/cdss.ttl` melalui rdflib. Mesin
SPARQL UPDATE adalah default. Mode dummy tetap tersedia dengan
`CDSS_DUMMY=1`.

## POST /api/evaluate

Request:

```json
{
  "conditions": ["CKD", "T2DM"],
  "drugs": ["Metformin"],
  "egfr": 22.0,
  "alt": 25.0
}
```

- `conditions` wajib ada dan boleh berupa daftar kosong.
- `drugs` minimal satu.
- `egfr` dan `alt` berupa angka int/float >= 0 atau `null`. String, boolean,
  NaN, dan Infinity ditolak.
- ID obat dan kondisi peka huruf besar-kecil dan harus sesuai nama lokal
  individu ontologi.
- Duplikat dihitung sekali dengan urutan pertama dipertahankan.
- Nilai lab kosong adalah `null`.

Respons:

```json
{
  "status": "UNSAFE",
  "alerts": [{
    "rule": "R1",
    "severity": "CONTRAINDICATED",
    "drugs": ["Metformin"],
    "title": "...",
    "rationale": "...",
    "source": "..."
  }],
  "alternatives": [{
    "replaces": "Metformin",
    "candidates": [{
      "drug": "Linagliptin",
      "verdict": "SAFE",
      "notes": []
    }],
    "remaining_alerts": []
  }],
  "missing_data": []
}
```

### Status dan urutan

- `UNSAFE` bila ada alert `CONTRAINDICATED`.
- `CAUTION` bila ada `WARNING` tanpa `CONTRAINDICATED`.
- `SAFE` bila tidak ada alert atau hanya alert `INFO`.
- Alert diurutkan severity menurun (`CONTRAINDICATED`, `WARNING`, `INFO`),
  lalu nomor aturan naik.
- `alerts[].drugs` mengikuti urutan obat pada request.

### Alternatif dan verdict

- Ada satu grup per obat resep yang terlibat sedikitnya satu alert, mengikuti
  urutan obat pada request.
- Kandidat adalah obat dengan `:inGroup` sama, `:eligibleAsAlternative true`,
  bukan obat itu sendiri, dan belum ada di resep.
- Kandidat diurutkan menurut verdict (`SAFE`, `SAFE_WITH_NOTE`, `REJECTED`)
  lalu id.
- Tidak ada alert pada kandidat menjadi `SAFE` dengan `notes: []`.
- Hanya alert `INFO` menjadi `SAFE_WITH_NOTE` dan mencantumkan ID aturan.
- Alert `WARNING` atau `CONTRAINDICATED` menjadi `REJECTED`; notes memuat
  seluruh ID aturan yang melibatkan kandidat, urut naik.
- `remaining_alerts` adalah field tambahan pada grup. Ia memuat alert yang
  tetap berlaku pada resep bila obat `replaces` dibuang tanpa kandidat:
  `[{"rule":"R4","drugs":["Ibuprofen"]}]`. Urutannya seperti `alerts`.
  Nilai `[]` berarti tidak ada alert tersisa.

### Missing data

`missing_data` memuat `"egfr"` dan/atau `"alt"` dengan urutan itu. Bila status
SAFE tetapi missing data tidak kosong, status memakai konstanta
`MISSING_DATA_ONLY_STATUS`, bernilai `"SAFE"` secara default.

### Header dummy

Setiap respons dummy memiliki `X-CDSS-Dummy: true`. Input valid yang tidak
cocok skenario juga memiliki `X-CDSS-Dummy-Match: unmatched`.
Mode sungguhan tidak mengirim header tersebut.

## Bentuk 422

Daftar obat kosong, ID tidak dikenal, dan kesalahan skema memakai satu bentuk:

```json
{
  "detail": {
    "message": "...",
    "unknown_drugs": [],
    "unknown_conditions": [],
    "errors": [{"field": "egfr", "message": "..."}]
  }
}
```

`errors` kosong untuk ID tidak dikenal dan daftar obat kosong.

## GET /api/catalog

Mengembalikan katalog dari ontologi:

```json
{
  "drugs": [{"id": "...", "label": "...", "group": "..."}],
  "conditions": [{"id": "...", "label": "...", "group": "..."}]
}
```

Drug dan condition diurutkan menurut id.

ID obat valid:

`Amlodipine`, `Atenolol`, `Celecoxib`, `Enalapril`, `Furosemide`,
`Glibenclamide`, `Hydrochlorothiazide`, `Ibuprofen`, `InsulinGlargine`,
`Ketoprofen`, `Linagliptin`, `Lisinopril`, `Losartan`, `Meloxicam`,
`Metformin`, `Naproxen`, `Omeprazole`, `Paracetamol`, `Sitagliptin`,
`Valsartan`.

ID kondisi valid:

`CKD`, `HTN`, `LD`, `OA`, `PUD`, `RA`, `T2DM`.

`LiverDisease` dan `Hypertension` adalah nama kelas, bukan individu, sehingga
bukan ID API yang valid.

## GET /api/rules

Mengembalikan R1-R9 dengan urutan numerik:

```json
[{
  "id": "R1",
  "title": "...",
  "severity": "CONTRAINDICATED",
  "description": "...",
  "source": "...",
  "swrl": "..."
}]
```

`swrl` bersifat opsional pada kontrak. R1 adalah satu-satunya aturan
`CONTRAINDICATED`; R8 adalah satu-satunya aturan `INFO`; lainnya `WARNING`.

## POST /api/sparql

Body:

```json
{"query": "SELECT ?d WHERE { ?d a :Biguanide }"}
```

Hanya SELECT dan ASK yang diterima. UPDATE, INSERT, DELETE, CONSTRUCT,
DESCRIBE, dan query gagal parse ditolak HTTP 400.

- SELECT: `{"vars":["d"],"rows":[{"d":"Metformin"}]}`
- ASK: `{"boolean":true}`
- Nilai berupa string; IRI dalam namespace ontologi dipendekkan ke nama lokal.
- Maksimum 1000 baris.
- Prefix `:` terikat ke namespace ontologi.
- Query dijalankan pada graf dasar terinferensi. rdflib tidak melakukan
  inferensi sendiri, sehingga backend menutup transitif `rdfs:subClassOf`
  untuk tipe individu saat pemuatan. Karena itu `?d a :NSAID` mengenali
  Celecoxib, Ibuprofen, Ketoprofen, Meloxicam, dan Naproxen.
