/*
 * Fixture UI untuk pengembangan dan demo frontend.
 *
 * PENTING: berkas ini BUKAN sumber kebenaran klinis dan BUKAN mesin aturan.
 * - Katalog/aturan di bawah hanya salinan tampilan agar UI bisa dikembangkan
 *   sebelum Role B menyerahkan endpoint.
 * - Saat backend aktif, app.js selalu memakai GET /api/catalog dan
 *   GET /api/rules; fixture ini tidak dipakai.
 * - Skenario demo (?demo=1) mengembalikan respons statis yang sudah ditulis
 *   tangan. Tidak ada inferensi di frontend.
 */
(function () {
  "use strict";

  window.CDSS_FIXTURES = {
    namespace: "http://www.semanticweb.org/cdss/ontology#",

    catalog: {
      drugs: [
        { id: "Metformin", label: "Metformin", group: "Antidiabetes" },
        { id: "Sitagliptin", label: "Sitagliptin", group: "Antidiabetes" },
        { id: "Linagliptin", label: "Linagliptin", group: "Antidiabetes" },
        { id: "Glimepiride", label: "Glimepiride", group: "Antidiabetes" },
        { id: "Pioglitazone", label: "Pioglitazone", group: "Antidiabetes" },
        { id: "Meloxicam", label: "Meloxicam", group: "NSAID" },
        { id: "Celecoxib", label: "Celecoxib", group: "NSAID" },
        { id: "Ibuprofen", label: "Ibuprofen", group: "NSAID" },
        { id: "Diclofenac", label: "Diclofenac", group: "NSAID" },
        { id: "Atenolol", label: "Atenolol", group: "Beta-blocker" },
        { id: "Bisoprolol", label: "Bisoprolol", group: "Beta-blocker" },
        { id: "Metoprolol", label: "Metoprolol", group: "Beta-blocker" },
        { id: "Atorvastatin", label: "Atorvastatin", group: "Statin" },
        { id: "Simvastatin", label: "Simvastatin", group: "Statin" },
        { id: "Furosemide", label: "Furosemide", group: "Diuretik" },
        { id: "Hydrochlorothiazide", label: "Hydrochlorothiazide", group: "Diuretik" },
        { id: "Amlodipine", label: "Amlodipine", group: "Antihipertensi" },
        { id: "Ramipril", label: "Ramipril", group: "Antihipertensi" },
        { id: "Losartan", label: "Losartan", group: "Antihipertensi" },
        { id: "Omeprazole", label: "Omeprazole", group: "Gastrointestinal" }
      ],
      conditions: [
        { id: "CKD", label: "CKD", group: "Ginjal" },
        { id: "T2DM", label: "T2DM", group: "Metabolik" },
        { id: "PUD", label: "PUD", group: "Gastrointestinal" },
        { id: "OA", label: "OA", group: "Muskuloskeletal" },
        { id: "RA", label: "RA", group: "Muskuloskeletal" },
        { id: "LiverDisease", label: "LiverDisease", group: "Hati" },
        { id: "Hypertension", label: "Hypertension", group: "Kardiovaskular" }
      ]
    },

    rules: [
      {
        id: "R1",
        title: "Metformin with eGFR < 30",
        severity: "CONTRAINDICATED",
        description: "Metformin dikontraindikasikan bila eGFR di bawah 30 mL/min/1.73 m2.",
        source: "FDA Metformin prescribing information (2016)"
      },
      {
        id: "R2",
        title: "Metformin with eGFR 30-44",
        severity: "WARNING",
        description: "Memulai metformin tidak dianjurkan dan dosis perlu dievaluasi pada eGFR 30-44.",
        source: "FDA Metformin prescribing information (2016)"
      },
      {
        id: "R3",
        title: "NSAID with peptic ulcer disease",
        severity: "CONTRAINDICATED",
        description: "NSAID dihindari pada PUD aktif atau riwayat perdarahan gastrointestinal.",
        source: "FDA NSAID labeling; ACG Clinical Guideline (2021)"
      },
      {
        id: "R4",
        title: "Atenolol with CKD or eGFR < 30",
        severity: "WARNING",
        description: "Atenolol diekskresikan melalui ginjal; dosis perlu disesuaikan pada CKD.",
        source: "FDA Atenolol prescribing information"
      },
      {
        id: "R5",
        title: "NSAID + diuretic in CKD",
        severity: "CONTRAINDICATED",
        description: "NSAID bersama diuretik pada CKD meningkatkan risiko cedera ginjal akut.",
        source: "KDIGO CKD Guideline (2012, diperbarui 2024)"
      },
      {
        id: "R6",
        title: "NSAID in CKD without diuretic",
        severity: "WARNING",
        description: "NSAID pada CKD tetap berisiko menurunkan GFR meskipun tanpa diuretik.",
        source: "KDIGO CKD Guideline (2012, diperbarui 2024)"
      },
      {
        id: "R7",
        title: "Statin with ALT > 120 or liver disease",
        severity: "CONTRAINDICATED",
        description: "Statin dikontraindikasikan pada penyakit hati aktif atau ALT > 3x ULN.",
        source: "FDA Atorvastatin prescribing information"
      },
      {
        id: "R8",
        title: "Sitagliptin with eGFR < 45",
        severity: "WARNING",
        description: "Dosis sitagliptin perlu diturunkan bila eGFR di bawah 45 mL/min/1.73 m2.",
        source: "FDA Sitagliptin prescribing information"
      }
    ],

    /*
     * Empat pasien demo untuk tombol muat cepat di form. Data ini harus
     * disamakan dengan keluaran ontology/build.py (pasien 01-04) milik A.
     * Tombol hanya mengisi form; tidak ada inferensi di frontend.
     */
    demoPatients: [
      {
        id: "P01",
        label: "Pasien 01",
        description: "SAFE — Metformin, eGFR 60",
        input: { conditions: ["T2DM"], drugs: ["Metformin"], egfr: 60.0, alt: null }
      },
      {
        id: "P02",
        label: "Pasien 02",
        description: "UNSAFE — R1 Metformin, eGFR 22",
        input: { conditions: ["CKD", "T2DM"], drugs: ["Metformin"], egfr: 22.0, alt: null }
      },
      {
        id: "P03",
        label: "Pasien 03",
        description: "CAUTION — R8 Sitagliptin, eGFR 40",
        input: { conditions: ["T2DM"], drugs: ["Sitagliptin"], egfr: 40.0, alt: null }
      },
      {
        id: "P04",
        label: "Pasien 04",
        description: "UNSAFE — R4 + R5, CKD dengan NSAID dan diuretik",
        input: {
          conditions: ["CKD"],
          drugs: ["Atenolol", "Ibuprofen", "Hydrochlorothiazide"],
          egfr: 35.0,
          alt: null
        }
      }
    ],

    scenarios: [
      {
        id: "DEMO-1",
        label: "Pasien 02, R1",
        description: "UNSAFE — R1 Metformin dengan CKD dan eGFR 22.",
        input: {
          conditions: ["CKD", "T2DM"],
          drugs: ["Metformin"],
          egfr: 22.0,
          alt: null
        },
        response: {
          status: "UNSAFE",
          alerts: [
            {
              rule: "R1",
              severity: "CONTRAINDICATED",
              drugs: ["Metformin"],
              title: "Metformin with eGFR < 30",
              rationale:
                "Metformin terutama diekskresikan melalui ginjal. Pada eGFR di bawah 30, akumulasi meningkatkan risiko asidosis laktat.",
              source: "FDA Metformin prescribing information (2016)"
            }
          ],
          alternatives: [
            {
              replaces: "Metformin",
              candidates: [
                { drug: "Linagliptin", verdict: "SAFE", notes: [] },
                { drug: "Sitagliptin", verdict: "SAFE_WITH_NOTE", notes: ["R8"] },
                { drug: "InsulinGlargine", verdict: "SAFE", notes: [] }
              ]
            }
          ],
          missing_data: []
        }
      },
      {
        id: "DEMO-2",
        label: "Metformin + Atorvastatin, eGFR 35, ALT 130",
        description: "Dua aturan sekaligus; satu alternatif masih menyisakan alert lain.",
        input: {
          conditions: ["T2DM"],
          drugs: ["Metformin", "Atorvastatin"],
          egfr: 35.0,
          alt: 130.0
        },
        response: {
          status: "UNSAFE",
          alerts: [
            {
              rule: "R7",
              severity: "CONTRAINDICATED",
              drugs: ["Atorvastatin"],
              title: "Atorvastatin with ALT > 120",
              rationale:
                "ALT 130 U/L melewati ambang 3x ULN. Statin dihentikan dan evaluasi hati dilakukan sebelum melanjutkan.",
              source: "FDA Atorvastatin prescribing information"
            },
            {
              rule: "R2",
              severity: "WARNING",
              drugs: ["Metformin"],
              title: "Metformin with eGFR 30-44",
              rationale:
                "eGFR 35 berada pada rentang 30-44. Metformin tidak dimulai; bila sudah dipakai, dosis ditinjau ulang.",
              source: "FDA Metformin prescribing information (2016)"
            }
          ],
          alternatives: [
            {
              replaces: "Metformin",
              candidates: [
                { drug: "Linagliptin", verdict: "SAFE", notes: [] },
                { drug: "Sitagliptin", verdict: "SAFE_WITH_NOTE", notes: ["R8"] }
              ]
            },
            {
              replaces: "Atorvastatin",
              candidates: [
                { drug: "Simvastatin", verdict: "REJECTED", notes: ["R7"] }
              ]
            }
          ],
          missing_data: []
        }
      },
      {
        id: "DEMO-3",
        label: "Meloxicam + Furosemide, CKD",
        description: "Triple whammy ginjal dan kandidat sekelas yang tetap ditolak.",
        input: {
          conditions: ["CKD", "OA"],
          drugs: ["Meloxicam", "Furosemide"],
          egfr: 35.0,
          alt: null
        },
        response: {
          status: "UNSAFE",
          alerts: [
            {
              rule: "R5",
              severity: "CONTRAINDICATED",
              drugs: ["Meloxicam", "Furosemide"],
              title: "NSAID + diuretic in CKD",
              rationale:
                "Kombinasi NSAID dan diuretik pada CKD mengurangi perfusi ginjal dan meningkatkan risiko cedera ginjal akut.",
              source: "KDIGO CKD Guideline (2012, diperbarui 2024)"
            }
          ],
          alternatives: [
            {
              replaces: "Meloxicam",
              candidates: [
                { drug: "Celecoxib", verdict: "REJECTED", notes: ["R5"] }
              ]
            }
          ],
          missing_data: []
        }
      },
      {
        id: "DEMO-4",
        label: "Sitagliptin, eGFR 40",
        description: "Peringatan dosis dengan alternatif yang tidak perlu penyesuaian.",
        input: {
          conditions: ["T2DM"],
          drugs: ["Sitagliptin"],
          egfr: 40.0,
          alt: null
        },
        response: {
          status: "CAUTION",
          alerts: [
            {
              rule: "R8",
              severity: "WARNING",
              drugs: ["Sitagliptin"],
              title: "Sitagliptin with eGFR < 45",
              rationale:
                "eGFR 40 berada di bawah 45. Dosis sitagliptin diturunkan menjadi 50 mg sekali sehari dan fungsi ginjal dipantau.",
              source: "FDA Sitagliptin prescribing information"
            }
          ],
          alternatives: [
            {
              replaces: "Sitagliptin",
              candidates: [
                { drug: "Linagliptin", verdict: "SAFE", notes: [] }
              ]
            }
          ],
          missing_data: []
        }
      },
      {
        id: "DEMO-7",
        label: "Pasien 04, R4 + R5",
        description: "Dua aturan sekaligus: Atenolol pada CKD dan NSAID + diuretik.",
        input: {
          conditions: ["CKD"],
          drugs: ["Atenolol", "Ibuprofen", "Hydrochlorothiazide"],
          egfr: 35.0,
          alt: null
        },
        response: {
          status: "UNSAFE",
          alerts: [
            {
              rule: "R5",
              severity: "CONTRAINDICATED",
              drugs: ["Ibuprofen", "Hydrochlorothiazide"],
              title: "NSAID + diuretic in CKD",
              rationale:
                "NSAID bersama diuretik pada CKD mengurangi perfusi ginjal dan meningkatkan risiko cedera ginjal akut.",
              source: "KDIGO CKD Guideline (2012, diperbarui 2024)"
            },
            {
              rule: "R4",
              severity: "WARNING",
              drugs: ["Atenolol"],
              title: "Atenolol with CKD",
              rationale:
                "Atenolol diekskresikan melalui ginjal. Pada CKD dosis perlu diturunkan dan laju jantung dipantau.",
              source: "FDA Atenolol prescribing information"
            }
          ],
          alternatives: [
            {
              replaces: "Ibuprofen",
              candidates: [
                { drug: "Paracetamol", verdict: "SAFE", notes: [] },
                { drug: "Celecoxib", verdict: "REJECTED", notes: ["R5"] }
              ]
            },
            {
              replaces: "Atenolol",
              candidates: [
                { drug: "Amlodipine", verdict: "SAFE", notes: [] }
              ]
            }
          ],
          missing_data: []
        }
      },
      {
        id: "DEMO-8",
        label: "Pasien 02, eGFR tepat 30",
        description: "Batas R1/R2: R1 tidak muncul, R2 muncul.",
        input: {
          conditions: ["CKD", "T2DM"],
          drugs: ["Metformin"],
          egfr: 30.0,
          alt: null
        },
        response: {
          status: "CAUTION",
          alerts: [
            {
              rule: "R2",
              severity: "WARNING",
              drugs: ["Metformin"],
              title: "Metformin with eGFR 30-44",
              rationale:
                "eGFR tepat 30 berada pada rentang 30-44. Metformin tidak dimulai; bila sudah dipakai, dosis ditinjau ulang.",
              source: "FDA Metformin prescribing information (2016)"
            }
          ],
          alternatives: [
            {
              replaces: "Metformin",
              candidates: [
                { drug: "Linagliptin", verdict: "SAFE", notes: [] },
                { drug: "Sitagliptin", verdict: "SAFE_WITH_NOTE", notes: ["R8"] }
              ]
            }
          ],
          missing_data: []
        }
      },
      {
        id: "DEMO-9",
        label: "Pasien 02, eGFR kosong",
        description: "Null bukan nol: tidak ada R1/R2 palsu, data kurang dilaporkan.",
        input: {
          conditions: ["CKD", "T2DM"],
          drugs: ["Metformin"],
          egfr: null,
          alt: null
        },
        response: {
          status: "CAUTION",
          alerts: [],
          alternatives: [],
          missing_data: ["egfr"]
        }
      },
      {
        id: "DEMO-5",
        label: "Metformin, eGFR tidak tersedia",
        description: "Null bukan nol: data yang hilang dilaporkan terpisah.",
        input: {
          conditions: ["T2DM"],
          drugs: ["Metformin"],
          egfr: null,
          alt: null
        },
        response: {
          status: "CAUTION",
          alerts: [],
          alternatives: [],
          missing_data: ["egfr"]
        }
      },
      {
        id: "DEMO-6",
        label: "Metformin, eGFR 60",
        description: "Kasus aman tanpa alert.",
        input: {
          conditions: ["T2DM"],
          drugs: ["Metformin"],
          egfr: 60.0,
          alt: null
        },
        response: {
          status: "SAFE",
          alerts: [],
          alternatives: [],
          missing_data: []
        }
      }
    ]
  };
})();
