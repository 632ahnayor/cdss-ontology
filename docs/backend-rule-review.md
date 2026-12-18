# Review SPARQL Aturan R1-R9

Bagian ini adalah ringkasan untuk review Peran A. Potongan berikut dieksekusi
sebagai SPARQL UPDATE pada rdflib. Bentuk `:swrl` di ontologi tetap dokumentasi.

| Rule | Eksekusi backend | Perbedaan dari SWRL |
|---|---|---|
| R1 | `?d a :Biguanide`, `?p :hasEGFR ?e`, `FILTER(?e < 30)` | Sama |
| R2 | Biguanide dan `FILTER(?e >= 30 && ?e < 45)` | Sama |
| R3 | NSAID dan kondisi bertipe `:PepticUlcerDisease` | Sama |
| R4 | NSAID dengan `UNION` kondisi CKD atau eGFR < 30 | Dua jalur dipadukan ke satu IRI alert |
| R5 | RAASInhibitor + Diuretic + NSAID | Melibatkan ketiga obat |
| R6 | RAASInhibitor + NSAID dan `FILTER NOT EXISTS` Diuretic | Negasi tidak dapat dinyatakan SWRL |
| R7 | NonNSAIDAnalgesic dengan `UNION` LiverDisease atau ALT > 120 | Dua jalur dipadukan |
| R8 | `?d = :Sitagliptin` dan eGFR < 45 | Hanya Sitagliptin, bukan semua DPP4 |
| R9 | Biguanide dengan `UNION` LiverDisease atau ALT > 120 | Dua jalur dipadukan |

Setiap update membuat IRI deterministik `CONCAT(STR(?rx), "/", "R<n>")`,
menambahkan `:Alert`, `:triggeredBy` individu rule yang dicari melalui
`:ruleId`, dan `:involvesDrug`.

Klasifikasi:

```sparql
INSERT { ?rx a :UnsafePrescription }
WHERE {
  ?rx :hasAlert ?alert .
  ?alert :triggeredBy ?rule .
  ?rule :hasSeverity ?severity .
  ?severity :rank 3 .
}
```

CAUTION hanya dibuat bila rank 2 ada dan rank 3 tidak ada. Kedua kelas
`owl:disjointWith`, sehingga backend tidak pernah memberi keduanya.
