# Hasil evaluasi CDSS

> **Status: belum dijalankan.** Berkas ini adalah templat dan petunjuk. Angka
> sebenarnya baru ditulis otomatis oleh `evaluation/evaluate.py` setelah Role B
> menyerahkan API asli dan server berjalan. Jangan mengisi angka secara manual.

## 1. Cara menjalankan

```bash
# 1. Backend harus aktif
uvicorn app.main:app --reload

# 2. Di terminal lain, dari root repo
python evaluation/evaluate.py --base-url http://127.0.0.1:8000

# 3. (opsional) gagalkan proses bila ada kasus tidak sesuai label
python evaluation/evaluate.py --fail-on-mismatch
```

Keluaran:

| Berkas | Isi |
| :--- | :--- |
| `evaluation/results.md` | laporan hasil (ditimpa setiap run) |
| `evaluation/results.json` | data mentah per kasus + metrik |
| `evaluation/label-agreement.csv` | lembar pemeriksaan label oleh Role A |

## 2. Dataset uji

`tests/cases.json` berisi 30 kasus yang labelnya dikutip dari guideline, bukan
dari kode aturan. Label dibuat Role C agar penilai tidak sama dengan penulis
aturan (Role B) atau pembuat ontologi (Role A).

| Kategori | Jumlah |
| :--- | ---: |
| positive | 8 |
| negative | 4 |
| boundary | 7 |
| multi_rule | 5 |
| missing_data | 3 |
| hierarchy | 3 |
| **Total** | **30** |

| Label status | Jumlah |
| :--- | ---: |
| UNSAFE | 4 |
| CAUTION | 16 |
| SAFE | 10 |

Cakupan aturan wajib: R1 (4 kasus), R2 (3), R3 (3), R4 (5), R5 (3), R6 (2),
R7 (2), R8 (2), R9 (4).

## 3. Metrik yang dilaporkan

1. **Akurasi status 3 kelas** dan confusion matrix UNSAFE/CAUTION/SAFE.
2. **Precision, recall, F1 per kelas** (one-vs-rest), macro, dan weighted F1.
3. **Deteksi biner**:
   - UNSAFE sebagai positif (metrik keselamatan paling kritis);
   - resep ber-alert (UNSAFE atau CAUTION) sebagai positif.
4. **Metrik per aturan R1–R9** dari himpunan `alerts[].rule`. `expected.rules`
   bersifat wajib muncul, sehingga alert tambahan dihitung sebagai false
   positive.
5. **Pelanggaran `must_not_fire`** untuk mengunci batas ambang.
6. **Latensi** rata-rata, median, p95, dan maksimum per request.
7. **Agreement label C–A**: persentase agreement dan Cohen's kappa setelah
   kolom `a_label` di `label-agreement.csv` diisi Role A.

## 4. Prosedur agreement label

1. Role C mengisi `c_label` dan `label_source` (sudah terisi).
2. Role A mengisi `a_label` (`UNSAFE`/`CAUTION`/`SAFE`) dan `a_notes` tanpa
   melihat `c_label` terlebih dahulu.
3. Jalankan ulang `evaluate.py`. Skrip menghitung agreement dan kappa, lalu
   menampilkan daftar disagreement di `results.md`.
4. Disagreement didiskusikan; bila label C salah, perbaiki `tests/cases.json`
   dan jalankan ulang evaluasi. Perubahan label harus tetap punya
   `label_source`.

Interpretasi kappa (Landis & Koch): <0,20 slight; 0,21–0,40 fair;
0,41–0,60 moderate; 0,61–0,80 substantial; 0,81–1,00 almost perfect.

## 5. Setelah evaluasi

Salin angka dari `results.md` ke Bab 4.5 laporan. Bagian yang wajib diperbarui:

- tabel ringkasan (akurasi, macro F1, recall UNSAFE, rule micro F1);
- confusion matrix;
- tabel per aturan dan daftar false negative;
- agreement C–A beserta kappa;
- analisis error dan ancaman validitas.

## 6. Batasan

- n = 30 kasus, termasuk 4 kasus R9; cukup untuk regresi kontrak, belum untuk klaim performa klinis.
- Satu pelabel (C) plus satu pemeriksa (A); belum ada validasi pakar independen.
  Bila tidak ada apoteker/dokter, tulis sebagai keterbatasan di Bab 2.4/Bab 5.
- Kasus memakai ID ontologi; perubahan kosakata oleh Role A memerlukan
  pembaruan `tests/cases.json` dan persetujuan sesuai aturan kontrak.
