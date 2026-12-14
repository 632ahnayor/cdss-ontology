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
- tab **Knowledge** menampilkan R1–R8 dan katalog;
- tombol **Pasien 01–04** memuat input yang sama dengan pasien demo di
  `ontology/cdss-demo-patients.ttl` (buatan `ontology/build.py`);
- tidak ada error di console browser (F12);
- ukuran browser 1280×800, zoom 100–110%, tab lain ditutup;
- notifikasi OS dimatikan; tidak ada token/`.env` di layar.

Siapkan tab kedua untuk `evaluation/results.md` dan tab ketiga untuk Protégé
(`ontology/cdss-with-demo-patients.ttl`, HermiT aktif) bila A ikut tampil.

## 2. Alur demo

> Tombol **Muat cepat pasien demo 01–04** mengisi form tanpa mengirim request.
> Di mode demo (`?demo=1`), respons statis dipilih dari input yang sama.

| Waktu | Aksi | Yang diucapkan / ditunjukkan |
| :--- | :--- | :--- |
| 0:00 | Tampilkan halaman **Pemeriksaan**; tunjukkan tombol **Pasien 01–04** | “CDSS ini memeriksa resep terhadap kondisi pasien memakai ontologi OWL dan 8 aturan klinis. Masukannya kondisi, obat, eGFR, dan ALT.” |
| 0:20 | Buka tab **Knowledge**; tunjukkan R1–R8, katalog 20 obat/7 kondisi, lalu contoh query **Pasien & obat** | “Aturan dan kosakata berasal dari ontologi; UI hanya menampilkan `GET /api/rules` dan `GET /api/catalog`. Query SPARQL bersifat baca-saja.” |
| 0:50 | Kembali ke **Pemeriksaan**; klik **Pasien 01**, lalu **Periksa resep** | “Contoh aman: Metformin dengan eGFR 60, tidak ada aturan yang terpicu. Status **SAFE**.” |
| 1:15 | Klik **Pasien 02**, lalu **Periksa resep** | “CKD dan T2DM dengan eGFR 22. R1 adalah kontraindikasi, status **UNSAFE**. Perhatikan rule, rasional, dan sumber pada alert.” |
| 1:40 | Tunjukkan **Saran alternatif** | “Linagliptin dan Insulin glargine **SAFE**; Sitagliptin **SAFE_WITH_NOTE** karena eGFR masih di bawah 45 (R8).” |
| 2:00 | Ubah eGFR Pasien 02 menjadi `30`, periksa lagi | “Tepat di batas: R1 tidak boleh muncul, R2 yang muncul. Status **CAUTION**. Ini diuji oleh TC-14.” |
| 2:20 | Klik **Pasien 03**, lalu **Periksa resep** | “Sitagliptin dengan eGFR 40 memicu R8; status **CAUTION**, dosis perlu diturunkan.” |
| 2:40 | Klik **Pasien 04**, lalu **Periksa resep** | “CKD dengan Atenolol, Ibuprofen, dan Hidroklorotiazid: R4 dan R5 sekaligus. Status **UNSAFE**.” |
| 3:05 | Tunjukkan alternatif Pasien 04 | “Paracetamol dan Amlodipine **SAFE**; Celecoxib **REJECTED** karena masih NSAID. Mengganti satu obat belum tentu membuat seluruh resep aman karena alert lain masih berlaku.” |
| 3:25 | Pasien 02; kosongkan eGFR; periksa | “Lab kosong dikirim sebagai `null`, bukan 0. Tidak ada R1/R2 palsu; panel **Data belum lengkap** muncul. Ini mencegah false positive.” |
| 3:45 | Buka DevTools device toolbar (iPhone/Pixel), muat ulang | “Satu halaman responsif; form dan hasil tetap terbaca di layar HP.” |
| 4:10 | Buka `evaluation/results.md` | “Evaluasi memakai 30 kasus berlabel guideline: precision, recall, F1 per kelas dan per aturan, plus recall UNSAFE dan agreement label dengan Role A.” Sebutkan angka utama bila sudah ada. |
| 4:45 | (Opsional, serahkan ke A) Protégé + HermiT + S1–S5 | “Sisi ontologi: hierarki kelas dan query demo dijalankan dengan reasoner HermiT.” |
| 5:20 | Kembali ke UI, tutup | “Kesimpulan: prototipe menggabungkan ontologi, aturan, dan evaluasi independen; keputusan akhir tetap pada klinisi.” |

## 3. Narasi cadangan (jika API mati saat rekaman)

Jangan mengaku hasil nyata. Ucapkan:

> “Backend sedang tidak aktif. Saya tampilkan mode demo UI dengan respons
> statis untuk memperlihatkan tata letak; hasil inferensi sebenarnya ada di
> rekaman evaluasi.”

Buka `http://127.0.0.1:8000/?demo=1`, klik tombol **Pasien 01–04** (atau
skenario tambahan), dan tunjukkan banner **Mode demo UI**. Untuk video final,
utamakan rekaman dengan API asli.

## 4. Titik yang wajib terlihat

- [ ] Tiga skenario pasien demo **02, 03, 04** ditampilkan (ditambah Pasien 01 sebagai baseline SAFE).
- [ ] Status SAFE, CAUTION, dan UNSAFE masing-masing minimal sekali.
- [ ] Satu alert CONTRAINDICATED dengan `rule`, `rationale`, dan `source`.
- [ ] Alternatif dengan verdict SAFE / SAFE_WITH_NOTE / REJECTED.
- [ ] Catatan bahwa substitusi belum tentu membuat seluruh resep aman.
- [ ] `null` tidak diperlakukan sebagai 0 dan `missing_data` terlihat.
- [ ] Batas R2 di eGFR 30,0 (R1 tidak muncul).
- [ ] Tab Knowledge: R1–R8, katalog, query SPARQL.
- [ ] Tampilan mobile.
- [ ] Angka evaluasi dan agreement C–A (atau status “belum diperiksa” bila jujur).

## 5. Setelah rekaman

- Simpan video di luar repo (jangan di-commit). Unggah ke Drive/YouTube
  unlisted, lalu isi tautan di `docs/demo-video.md`.
- Pastikan tidak ada data pribadi, token, atau path lokal yang sensitif.
- Cocokkan istilah di video dengan `docs/rules.md` milik A dan
  `README.md` milik B.
