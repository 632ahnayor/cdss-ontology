# Draf laporan — Bab 4.5 dan Bab 5 (Role C)

> **Catatan integrasi.** Berkas ini milik Role C dan hanya memuat Bab 4.5 serta
> Bab 5. Jangan menyalin angka sebelum `evaluation/evaluate.py` dijalankan
> terhadap API asli. Placeholder bertanda `[…]` diisi dari
> `evaluation/results.md`, bukan dikarang.
>
> Bab lain: Bab 1–2 dan 3.1–3.3 oleh A; Bab 3.4–3.6 dan 4 (kecuali 4.5) oleh B;
> integrasi akhir oleh A.

---

## Bab 4.5 Evaluasi

### 4.5.1 Tujuan evaluasi

Evaluasi menjawab empat pertanyaan:

1. Seberapa akurat sistem mengklasifikasikan resep menjadi `UNSAFE`,
   `CAUTION`, atau `SAFE` dibanding label yang diturunkan dari guideline?
2. Aturan mana (R1–R9) yang paling sering menjadi false positive atau false
   negative?
3. Apakah sistem menangani kasus batas, kombinasi beberapa aturan, hierarki
   kelas obat, dan data laboratorium yang hilang (`null`) sesuai kontrak?
4. Seberapa jauh label Role C disepakati oleh pemeriksa independen (Role A)?

Evaluasi bersifat *black-box*: skrip hanya memanggil `POST /api/evaluate` dan
tidak mengimpor `app/rules.py`. Dengan begitu, penilai tidak mengetahui
implementasi aturan saat menetapkan label.

### 4.5.2 Dataset dan pelabelan

Sumber data pasien uji adalah `tests/cases.json` (30 kasus). Setiap kasus
memiliki `label_source` berupa kutipan/rujukan guideline, misalnya FDA
prescribing information, KDIGO CKD Guideline, dan ACG Clinical Guideline.
Label tidak diambil dari kode aturan atau dari keluaran sistem.

| Kategori | Jumlah | Tujuan |
| :--- | ---: | :--- |
| positive | 8 | satu aturan harus terpicu |
| negative | 4 | tidak ada aturan yang boleh terpicu |
| boundary | 7 | mengunci ambang (29,9/30,0/45,0; ALT 120,0/120,1; sitagliptin 45,0/44,9) |
| multi_rule | 5 | dua aturan atau lebih pada satu resep |
| missing_data | 3 | lab `null` dan fallback kondisi |
| hierarchy | 3 | Celecoxib harus dikenali sebagai NSAID |
| **Total** | **30** | |

| Label status | Jumlah |
| :--- | ---: |
| UNSAFE | 4 |
| CAUTION | 16 |
| SAFE | 10 |

Cakupan aturan wajib: R1 (4 kasus), R2 (3), R3 (3), R4 (5), R5 (3), R6 (2),
R7 (2), R8 (2), R9 (4). Setiap kasus juga menetapkan `must_not_fire` untuk
menangkap aturan yang seharusnya tidak muncul, terutama pada kasus batas dan
negatif. R9 diuji pada 4 kasus (TC-08, TC-17, TC-24, TC-27) sesuai ketentuan
3–4 kasus R9.

Contoh format satu kasus (TC-14):

```json
{
  "id": "TC-14",
  "category": "boundary",
  "input": {"conditions": ["T2DM"], "drugs": ["Metformin"], "egfr": 30.0, "alt": 25.0},
  "expected": {"status": "CAUTION", "rules": ["R2"], "must_not_fire": ["R1", "R9"]},
  "label_source": "Label metformin HCl ...: memulai metformin tidak dianjurkan pada eGFR 30-45..."
}
```

**Independensi pelabel.** Role C menulis label sebelum membaca atau mengubah
`app/rules.py`. Role A kemudian memeriksa label tanpa melihat `c_label` lebih
dahulu, lalu mengisi kolom `a_label` pada `evaluation/label-agreement.csv`.
Dengan pemisahan ini, penilai tidak sama dengan penulis aturan (B) atau
pembuat ontologi (A), sesuai pembagian tugas pada panduan.

### 4.5.3 Prosedur evaluasi

1. Jalankan backend: `uvicorn app.main:app --reload`.
2. Jalankan `python evaluation/evaluate.py --base-url http://127.0.0.1:8000`.
3. Skrip mengirim setiap `input` ke `POST /api/evaluate`, mencatat status,
   himpunan `alerts[].rule`, `missing_data`, dan latensi.
4. Skrip membandingkan hasil dengan `expected.status`, `expected.rules`
   (wajib muncul), dan `expected.must_not_fire` (tidak boleh muncul).
5. Hasil ditulis ke `evaluation/results.md` dan `results.json`; agreement
   dihitung dari `label-agreement.csv`.
6. `pytest -q` menjalankan uji kontrak tambahan: bentuk respons, HTTP 422 untuk
   input tidak valid, `null` tidak menjadi 0, katalog/aturan tersedia, SPARQL
   read-only, dan UI disajikan.

### 4.5.4 Definisi metrik

Untuk setiap kelas $c$ (UNSAFE, CAUTION, SAFE), dengan TP/FP/FN one-vs-rest:

$$
P_c=\frac{TP_c}{TP_c+FP_c},\qquad
R_c=\frac{TP_c}{TP_c+FN_c},\qquad
F1_c=\frac{2P_cR_c}{P_c+R_c}.
$$

- **Macro** = rata-rata $P$, $R$, $F1$ dari tiga kelas.
- **Weighted F1** = rata-rata $F1_c$ berbobot support kelas.
- **Recall UNSAFE** dilaporkan terpisah karena false negative pada UNSAFE
  adalah kesalahan paling berbahaya secara klinis.
- **Deteksi alert** memperlakukan UNSAFE dan CAUTION sebagai positif, untuk
  mengukur kemampuan menyaring resep yang perlu perhatian.
- **Metrik per aturan** menghitung TP/FP/FN dari keanggotaan rule ID pada
  `alerts`. `expected.rules` bersifat wajib, sehingga alert tambahan dihitung
  sebagai FP.
- **Agreement** = persentase label C yang sama dengan label A. **Cohen's
  kappa** mengoreksi kesepakatan karena kebetulan:

$$
\kappa=\frac{p_o-p_e}{1-p_e}.
$$

### 4.5.5 Hasil

> Isi tabel berikut dari `evaluation/results.md` setelah evaluasi dijalankan.
> Jangan mengisi dengan angka perkiraan.

**Ringkasan**

| Metrik | Nilai |
| :--- | ---: |
| Akurasi status (3 kelas) | [ … ] |
| Macro precision | [ … ] |
| Macro recall | [ … ] |
| Macro F1 | [ … ] |
| Weighted F1 | [ … ] |
| Recall UNSAFE | [ … ] |
| Precision alert (non-SAFE) | [ … ] |
| Recall alert (non-SAFE) | [ … ] |
| F1 alert (non-SAFE) | [ … ] |
| Rule micro F1 | [ … ] |
| Rule macro F1 | [ … ] |
| Agreement C–A | [ … ] (n = [ … ]/30) |
| Cohen's kappa | [ … ] |

**Confusion matrix**

| Label \ Prediksi | UNSAFE | CAUTION | SAFE |
| :--- | ---: | ---: | ---: |
| UNSAFE | [ … ] | [ … ] | [ … ] |
| CAUTION | [ … ] | [ … ] | [ … ] |
| SAFE | [ … ] | [ … ] | [ … ] |

**Per aturan**

| Aturan | Support | TP | FP | FN | Precision | Recall | F1 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R1 | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] |
| R2 | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] |
| R3 | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] |
| R4 | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] |
| R5 | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] |
| R6 | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] |
| R7 | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] |
| R8 | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] |
| R9 | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] | [ … ] |

**Latensi**

| Metrik | Nilai |
| :--- | ---: |
| Rata-rata | [ … ] ms |
| Median | [ … ] ms |
| p95 | [ … ] ms |
| Maksimum | [ … ] ms |

### 4.5.6 Analisis kesalahan

Kesalahan diklasifikasikan ke lima pola berikut; daftar kasus konkret diambil
dari bagian “Kasus yang tidak sesuai” pada `results.md`.

1. **False negative UNSAFE** — sistem menyebut SAFE/CAUTION padahal label
   UNSAFE. Ini prioritas tertinggi. Periksa apakah aturan kontraindikasi tidak
   terpicu karena ID obat/kondisi berbeda, hierarki kelas tidak terbaca, atau
   `null` membuat aturan dilewati.
2. **False positive** — alert muncul pada kasus negatif. Periksa ambang
   (misalnya 30,0 vs 29,9), pencocokan kondisi, atau aturan yang terlalu luas.
3. **Kesalahan batas** — satu nilai tepat di ambang salah masuk kelas.
   Bandingkan TC-13/TC-14/TC-15 (metformin), TC-16/TC-17 (ALT/R9), dan
   TC-18/TC-19 (sitagliptin).
4. **Kesalahan hierarki** — Celecoxib tidak dikenali sebagai NSAID, sehingga
   R3/R5/R6 tidak terpicu (TC-28–TC-30). Cek reasoner/klasifikasi kelas.
5. **Kesalahan multi-rule/missing data** — status tidak mengikuti aturan
   terberat, atau `null` diperlakukan sebagai 0/normal. Bandingkan TC-20–TC-27.

Untuk setiap temuan, catat: ID kasus, label dan sumber, keluaran API, aturan
yang terpicu, dugaan akar masalah, dan tindakan (perbaiki aturan, perbaiki
label, atau perbaiki kosakata). Perbaikan aturan adalah milik B; perubahan
kosakata milik A; perubahan label milik C.

### 4.5.7 Ancaman validitas

- **Ukuran sampel kecil (n = 30).** Cukup untuk regresi kontrak dan sanity
  check, belum untuk klaim performa klinis. Interval kepercayaan tidak
  dilaporkan karena sampel kecil.
- **Satu pelabel + satu pemeriksa.** Label C dapat bias. Agreement C–A
  dilaporkan apa adanya; disagreement tidak dihapus.
- **Belum ada validasi pakar independen.** Bila tidak ada apoteker/dokter yang
  tersedia, ini ditulis sebagai keterbatasan (lihat Bab 2.4/Bab 5), bukan
  diklaim sebagai validasi klinis.
- **Ketergantungan kosakata.** ID obat/kondisi harus sama dengan nama lokal
  ontologi. Perubahan kosakata oleh A dapat mengubah hasil; kasus dan skema
  harus diperbarui bersama.
- **Independensi label.** C tidak membaca `app/rules.py`, tetapi tetap bagian
  dari tim yang sama. Pemeriksaan A mengurangi, bukan menghilangkan, bias
  konfirmasi.
- **Lingkungan.** Latensi bergantung pada mesin; angka latency bukan patokan
  produksi. Hasil dijalankan pada [ … ] (isi OS/CPU/Python) bila diperlukan.

### 4.5.8 Reproduksibilitas

```bash
pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app --reload
python evaluation/evaluate.py --base-url http://127.0.0.1:8000
pytest -q
```

Semua keluaran bersifat deterministik untuk input dan versi aturan yang sama.
`results.json` menyimpan respons mentah per kasus sehingga tabel dapat
diperiksa ulang tanpa memanggil API lagi.

---

## Bab 5 Kesimpulan dan Saran

### 5.1 Kesimpulan

1. Prototipe CDSS berhasil menghubungkan ontologi OWL 2, sembilan aturan klinis
   R1–R9, dan antarmuka satu halaman yang responsif. Pengguna dapat memasukkan
   kondisi, obat, eGFR, dan ALT, lalu menerima status `UNSAFE`/`CAUTION`/`SAFE`
   (alert `INFO` saja tetap `SAFE`) beserta alert, sumber, dan simulasi
   alternatif.
2. Evaluasi dilakukan dengan 30 kasus yang labelnya berasal dari guideline dan
   diperiksa silang oleh Role A, sehingga penilai tidak sama dengan penulis
   aturan. Pada konfigurasi yang diuji, sistem memperoleh akurasi [ … ],
   macro F1 [ … ], recall UNSAFE [ … ], dan rule micro F1 [ … ].
3. Agreement label C–A sebesar [ … ] (kappa [ … ], n = [ … ]) menunjukkan
   tingkat kesepakatan [ … ]. Disagreement yang tersisa dibahas dan
   didokumentasikan, bukan dihapus.
4. Kasus batas, multi-rule, hierarki Celecoxib sebagai NSAID, dan `null`
   diuji eksplisit. [ … kesimpulan khusus: bagian mana yang lulus/gagal … ]
5. Keterbatasan utama adalah ukuran sampel kecil, satu pelabel utama, dan
   belum adanya validasi pakar independen. Hasil ini menunjukkan kelayakan
   prototipe, bukan kesiapan klinis.

### 5.2 Keterbatasan

- Dataset uji 30 kasus belum mewakili populasi pasien nyata; distribusi
  kondisi/obat tidak seimbang.
- Belum ada apoteker/dokter yang memvalidasi label dan keluaran. Bila tidak
  tersedia sampai pengumpulan, hal ini ditulis sebagai keterbatasan.
- Aturan dieksekusi sebagai SPARQL UPDATE di backend, bukan SWRL; bentuk SWRL
  hanya anotasi. Evaluasi mengukur implementasi SPARQL, bukan reasoner SWRL.
- Alternatif hanya disimulasikan dalam kelompok terapi yang sama dan belum
  memperhitungkan harga, ketersediaan, alergi, interaksi obat-obat lain, atau
  preferensi pasien; catatan `remaining_alerts` mengingatkan bahwa substitusi
  belum tentu membuat seluruh resep aman.
- Latensi diukur pada satu mesin pengembangan, bukan lingkungan produksi.

### 5.3 Saran

1. Tambah kasus uji, terutama false negative UNSAFE dan interaksi tiga obat,
   lalu hitung interval kepercayaan (misalnya bootstrap).
2. Libatkan minimal satu apoteker/dokter untuk memeriksa label dan menilai
   apakah saran alternatif dapat diterima secara klinis.
3. Tambahkan uji properti untuk ambang (nilai tepat di batas) dan uji
   regresi kosakata agar perubahan ontologi tidak diam-diam mengubah hasil.
4. Perluas cakupan alternatif: dosis, kontraindikasi lain, biaya, dan
   ketersediaan; jelaskan bahwa UI hanya menyarankan, bukan meresepkan.
5. Pertimbangkan audit log dan penjelasan per aturan (mengapa terpicu/tidak)
   untuk mendukung penggunaan nyata dan penelitian lanjutan.
