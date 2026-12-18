# Skrip demo CDSS

**Durasi target:** 6–7 menit · **Perekam:** Role C · **Pembicara:** C (bagian
Protégé dapat diserahkan ke A)

Dokumen ini milik Role C. Bagian Protégé adalah sisipan opsional dari A;
query S1–S5 tetap milik A dan tidak diubah di sini.

## 1. Persiapan (10 menit sebelum rekaman)

```bash
# dari root repo
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app --reload
```

Buka `http://127.0.0.1:8000` dan pastikan:

- badge kanan atas menunjukkan **API terhubung**;
- `GET /api/catalog`, `GET /api/rules`, dan satu `POST /api/evaluate` berhasil;
- tab **Knowledge** menampilkan R1–R9 dan katalog 20 obat/7 kondisi;
- tombol **Pasien 01–04** memuat input yang sama dengan empat kasus bertanda
  `demo_patient` di `tests/cases.json` (satu-satunya sumber data pasien):
  Pasien 01 = TC-09, Pasien 02 = TC-01, Pasien 03 = TC-19, Pasien 04 = TC-23.
  Berkas turunan `ontology/demo-patients.ttl` dan `ontology/cdss-protege.ttl`
  dihasilkan A lewat `ontology/build.py` dari kasus yang sama;
- tidak ada error di console browser (F12);
- ukuran browser 1280×800, zoom 100–110%, tab lain ditutup;
- notifikasi OS dimatikan; tidak ada token/`.env` di layar.

Siapkan tab kedua untuk `evaluation/results.md` dan tab ketiga untuk Protégé
(`ontology/cdss-protege.ttl`, HermiT aktif) bila A ikut tampil.

## 2. Alur demo

> Tombol **Muat cepat pasien demo 01–04** mengisi form tanpa mengirim request.
> Di mode demo (`?demo=1`), respons statis dipilih dari input yang sama.
> Di backend asli, alert R8 berstatus `INFO` saja sehingga status tetap `SAFE`;
> R2–R7 dan R9 berstatus `WARNING` (status `CAUTION` bila tidak ada R1);
> hanya R1 yang `CONTRAINDICATED` (`UNSAFE`).

| Waktu | Aksi | Yang diucapkan / ditunjukkan |
| :--- | :--- | :--- |
| 0:00 | Tampilkan halaman **Pemeriksaan**; tunjukkan tombol **Pasien 01–04** | “CDSS ini memeriksa resep terhadap kondisi pasien memakai ontologi OWL dan 9 aturan klinis R1–R9. Masukannya kondisi, obat, eGFR, dan ALT.” |
| 0:20 | Buka tab **Knowledge**; tunjukkan R1–R9, katalog 20 obat/7 kondisi, lalu contoh query **Pasien & obat** | “Aturan dan kosakata berasal dari ontologi; UI hanya menampilkan `GET /api/rules` dan `GET /api/catalog`. Query SPARQL bersifat baca-saja.” |
| 0:50 | Kembali ke **Pemeriksaan**; klik **Pasien 01**, lalu **Periksa resep** | “Contoh aman: Metformin dengan eGFR 60 dan ALT 25, tidak ada aturan yang terpicu. Status **SAFE**.” |
| 1:15 | Klik **Pasien 02**, lalu **Periksa resep** | “CKD dan T2DM dengan eGFR 22. R1 adalah kontraindikasi, status **UNSAFE**. Perhatikan rule, rasional, dan sumber pada alert.” |
| 1:40 | Tunjukkan **Saran alternatif** | “Insulin glargine dan Linagliptin **SAFE**; Sitagliptin **SAFE_WITH_NOTE** karena eGFR masih di bawah 45 (R8).” |
| 2:00 | Ubah eGFR Pasien 02 menjadi `30`, periksa lagi | “Tepat di batas: R1 tidak boleh muncul, R2 yang muncul. Status **CAUTION**. Ini diuji oleh TC-14.” |
| 2:20 | Klik **Pasien 03**, lalu **Periksa resep** | “Sitagliptin dengan eGFR 44,9 memicu R8. R8 hanya **INFO** untuk penyesuaian dosis, jadi status tetap **SAFE**; ini diuji TC-19.” |
| 2:40 | Klik **Pasien 04**, lalu **Periksa resep** | “CKD dengan Lisinopril, Hidroklorotiazid, dan Ibuprofen: R4 dan R5 sekaligus, keduanya **WARNING**, sehingga status **CAUTION**.” |
| 3:05 | Tunjukkan alternatif Pasien 04 | “Untuk Ibuprofen, Paracetamol **SAFE**; Celecoxib, Ketoprofen, Meloxicam, dan Naproxen tetap **REJECTED** karena masih NSAID (R4 + R5). Mengganti Lisinopril atau Hidroklorotiazid masih menyisakan alert R4 (dan R6 bila diuretik diganti tanpa menghapus NSAID), jadi substitusi satu obat belum tentu membuat seluruh resep aman.” |
| 3:30 | Pasien 02; kosongkan eGFR; periksa | “Lab kosong dikirim sebagai `null`, bukan 0. Tidak ada R1/R2 palsu; status tetap **SAFE** dan panel **Data belum lengkap** menampilkan `egfr`. Ini mencegah false positive.” |
| 3:50 | Klik **Pasien 01**; ubah ALT menjadi `120,1` (atau di mode demo pilih skenario **R9 Metformin + ALT 120,1**); periksa | “R9 memicu **WARNING** untuk Metformin dengan ALT > 120 atau penyakit hati; status **CAUTION**. Nilai tepat 120,0 tidak memicu R9 (TC-16), sedangkan 120,1 memicu (TC-17).” |
| 4:15 | Buka DevTools device toolbar (iPhone/Pixel), muat ulang | “Satu halaman responsif; form dan hasil tetap terbaca di layar HP.” |
| 4:40 | Buka `evaluation/results.md` | “Evaluasi memakai 30 kasus berlabel guideline, termasuk 4 kasus R9 (TC-08, TC-17, TC-24, TC-27): precision, recall, F1 per kelas dan per aturan, plus recall UNSAFE dan agreement label dengan Role A.” Sebutkan angka utama bila sudah ada. |
| 5:15 | (Opsional, serahkan ke A) Protégé + HermiT + S1–S5 | “Sisi ontologi: hierarki kelas dan query demo dijalankan dengan reasoner HermiT pada `cdss-protege.ttl`.” |
| 5:50 | Kembali ke UI, tutup | “Kesimpulan: prototipe menggabungkan ontologi, 9 aturan, dan evaluasi independen; keputusan akhir tetap pada klinisi.” |

## 3. Narasi cadangan (jika API mati saat rekaman)

Jangan mengaku hasil nyata. Ucapkan:

> “Backend sedang tidak aktif. Saya tampilkan mode demo UI dengan respons
> statis untuk memperlihatkan tata letak; hasil inferensi sebenarnya ada di
> rekaman evaluasi.”

Buka `http://127.0.0.1:8000/?demo=1`, klik tombol **Pasien 01–04** (atau
skenario tambahan yang muncul di bawahnya), dan tunjukkan banner **Mode demo
UI**. Untuk video final, utamakan rekaman dengan API asli.

## 4. Titik yang wajib terlihat

- [ ] Tiga skenario pasien demo **02, 03, 04** ditampilkan (ditambah Pasien 01 sebagai baseline SAFE).
- [ ] Status SAFE, CAUTION, dan UNSAFE masing-masing minimal sekali.
- [ ] Pasien 03 menunjukkan R8 `INFO` dengan status tetap SAFE.
- [ ] Satu alert CONTRAINDICATED (R1) dengan `rule`, `rationale`, dan `source`.
- [ ] R9 `WARNING` (Metformin + ALT 120,1 atau kondisi LD); batas ALT 120,0 tidak memicu.
- [ ] Alternatif dengan verdict SAFE / SAFE_WITH_NOTE / REJECTED.
- [ ] Catatan bahwa substitusi belum tentu membuat seluruh resep aman (termasuk `remaining_alerts`).
- [ ] `null` tidak diperlakukan sebagai 0 dan `missing_data` terlihat.
- [ ] Batas R2 di eGFR 30,0 (R1 tidak muncul).
- [ ] Tab Knowledge: R1–R9, katalog, query SPARQL.
- [ ] Tampilan mobile.
- [ ] Angka evaluasi dan agreement C–A (atau status “belum diperiksa” bila jujur).

## 5. Setelah rekaman

- Simpan video di luar repo (jangan di-commit). Unggah ke Drive/YouTube
  unlisted, lalu isi tautan di `docs/demo-video.md`.
- Pastikan tidak ada data pribadi, token, atau path lokal yang sensitif.
- Cocokkan istilah di video dengan `docs/traceability.md` milik A dan
  `README.md` milik B.
