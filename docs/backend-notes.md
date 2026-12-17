# Catatan Backend

## Model data ontologi

- `:Patient`, `:Prescription`, `:Drug`, `:DiseaseCondition`,
  `:ClinicalRule`, `:Severity`, `:TherapeuticGroup`, dan `:Alert`
  adalah kelas inti.
- `:hasCondition` menghubungkan pasien dengan kondisi.
- `:forPatient` menghubungkan resep dengan pasien.
- `:hasDrug` menghubungkan resep dengan obat.
- `:inGroup` mengelompokkan obat untuk substitusi.
- `:hasAlert` menghubungkan resep dengan alert.
- `:triggeredBy` menghubungkan alert dengan individu `:ClinicalRule`.
- `:involvesDrug` menyebut obat yang dilibatkan alert.
- `:rank` ada pada individu severity; nilainya 3, 2, dan 1.
- `:UnsafePrescription` dan `:CautionPrescription` adalah subclass
  `:Prescription` yang saling `owl:disjointWith`.
- Individu obat dan kondisi memakai nama lokal sebagai ID API.
- Hierarki kelas obat dan kondisi dipakai untuk penurunan tipe.

## Alur inferensi

1. `store.py` memuat `ontology/cdss.ttl` sekali melalui singleton malas.
2. Graf dasar terinferensi dibangun dengan menutup transitif
   `rdfs:subClassOf` untuk setiap tipe individu.
3. Setiap request membuat salinan graf dasar dan menambahkan satu pasien,
   satu resep, kondisi, obat, serta lab yang tidak null.
4. `rules.py` menjalankan sembilan SPARQL UPDATE yang telah dikompilasi.
5. Alert dikumpulkan dan diurutkan berdasarkan rank serta nomor aturan.
6. `checks.py` menentukan `missing_data` dari tipe obat dan jalur kondisi.
7. `alternatives.py` memakai ulang graf kerja yang sama untuk menghapus
   alert dan mengganti himpunan obat.
8. `engine.py` menyusun status, alert, alternatif, dan missing data.

## Keputusan

- `rdflib` tidak melakukan inferensi OWL. Backend menutup tipe kelas secara
  eksplisit agar `?d a :NSAID` mengenali subclass seperti Celecoxib.
- Graf dasar dibaca saja. Setiap request mendapat salinan graf terinferensi,
  sehingga request bersamaan tidak berbagi state sementara.
- Nilai lab dibuat sebagai `xsd:decimal` dari `Decimal(str(nilai))`.
  `null` tidak pernah ditulis sebagai triple atau dianggap nol.
- SPARQL UPDATE dipakai untuk aturan; anotasi `:swrl` tetap dokumentasi.
- R4, R7, dan R9 memakai `UNION` untuk dua jalur pemicu.
- R6 memakai `FILTER NOT EXISTS` untuk menolak diuretik.
- R8 membatasi pemicu pada individu `:Sitagliptin`, bukan semua DPP4.
- Klasifikasi resep memakai rank 3 untuk UNSAFE dan rank 2 untuk CAUTION.
- Alternatif dievaluasi hanya dalam satu `:inGroup`.
- Kandidat dinilai dengan input lab yang sama; lab null tidak dipropagasikan
  ke `missing_data` selama simulasi.

## Keterbatasan

- Inferensi hanya menutup tipe `rdfs:subClassOf`; bukan reasoner OWL penuh.
- Mesin ini belum menghitung dosis atau membedakan terapi baru/lama.
- Simulasi alternatif hanya satu kali substitusi.
- `CDSS_DUMMY=1` mempertahankan skenario dummy untuk acuan dan debugging.

## Ketidakcocokan dokumen/repo

- Header `ontology/cdss.ttl` masih menyebut v2.0 dan R1-R8, sedangkan
  `owl:versionInfo` adalah 2.1 dan ontologi memuat R1-R9.
- `ontology/demo-patients.ttl` saat ini berisi salinan `cdss.ttl`, bukan
  data pasien.
- SWRL R8 merujuk kelas `DoseAdjustment` yang tidak dideklarasikan.
