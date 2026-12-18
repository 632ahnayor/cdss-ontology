# Video demo CDSS

**Status:** belum direkam · **Pemilik:** Role C

> Berkas video tidak di-commit ke repo. Simpan di luar repo, unggah sebagai
> tautan unlisted, lalu isi tabel di bawah.

## Tautan

| Item | Nilai |
| :--- | :--- |
| Judul video | Demo CDSS — Pemeriksaan Keamanan Resep Berbasis Ontologi |
| Durasi | _isi_ (target 6–7 menit) |
| Tanggal rekaman | _isi_ |
| Perekrut | _isi_ |
| Tautan video | _isi tautan Drive/YouTube unlisted_ |
| Cadangan (opsional) | _isi_ |

## Cakupan rekaman

- [ ] Tombol **Muat cepat pasien demo 01–04**; tiga skenario wajib: pasien 02, 03, 04.
- [ ] Status SAFE, CAUTION, UNSAFE.
- [ ] Pasien 03: R8 `INFO` tetap berstatus SAFE.
- [ ] Alert R1 (`CONTRAINDICATED`) dengan rationale dan source.
- [ ] Alert R9 (`WARNING`) untuk Metformin dengan ALT > 120 atau penyakit hati.
- [ ] Alternatif SAFE, SAFE_WITH_NOTE, REJECTED.
- [ ] Catatan substitusi yang masih menyisakan alert lain (`remaining_alerts`).
- [ ] Batas ambang (eGFR 30,0; ALT 120,0/120,1; sitagliptin 45,0/44,9).
- [ ] `null` dan `missing_data` (tidak dianggap 0).
- [ ] Tab Knowledge: R1–R9, katalog, SPARQL baca-saja.
- [ ] Tampilan mobile.
- [ ] Angka evaluasi dan status agreement label.
- [ ] (Opsional, oleh A) Protégé + HermiT + S1–S5.

## Berkas pendukung

- `docs/demo-script.md` — naskah dan urutan aksi.
- `evaluation/results.md` — angka yang ditampilkan.
- `evaluation/label-agreement.csv` — status pemeriksaan label.
- `tests/cases.json` — 30 kasus yang dipakai saat demo evaluasi, termasuk 4 kasus R9 dan penanda `demo_patient` untuk pasien 01–04.
