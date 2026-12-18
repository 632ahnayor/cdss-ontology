/*
 * Fixture UI untuk pengembangan dan demo frontend.
 *
 * PENTING: berkas ini BUKAN sumber kebenaran klinis dan BUKAN mesin aturan.
 * - Katalog dan 9 aturan di bawah disalin dari GET /api/catalog dan
 *   GET /api/rules (ontologi v2.1, R1-R9) agar UI bisa dikembangkan dan
 *   didemokan lewat ?demo=1 tanpa backend.
 * - Saat backend aktif, app.js selalu memakai GET /api/catalog dan
 *   GET /api/rules; fixture ini tidak dipakai untuk inferensi.
 * - Skenario demo (?demo=1) mengembalikan respons statis yang sudah ditulis
 *   tangan. Tidak ada inferensi di frontend.
 * - Empat pasien demo (P01-P04) memakai input dari tests/cases.json
 *   (TC-09, TC-01, TC-19, TC-23) agar selaras dengan sumber data pasien.
 */
window.CDSS_FIXTURES = {
  "namespace": "http://www.semanticweb.org/cdss/ontology#",
  "catalog": {
    "drugs": [
      {
        "id": "Amlodipine",
        "label": "Amlodipine",
        "group": "Blood-pressure lowering"
      },
      {
        "id": "Atenolol",
        "label": "Atenolol",
        "group": "Blood-pressure lowering"
      },
      {
        "id": "Celecoxib",
        "label": "Celecoxib",
        "group": "Pain / analgesia"
      },
      {
        "id": "Enalapril",
        "label": "Enalapril",
        "group": "Blood-pressure lowering"
      },
      {
        "id": "Furosemide",
        "label": "Furosemide",
        "group": "Blood-pressure lowering"
      },
      {
        "id": "Glibenclamide",
        "label": "Glibenclamide (glyburide)",
        "group": "Glucose lowering"
      },
      {
        "id": "Hydrochlorothiazide",
        "label": "Hydrochlorothiazide",
        "group": "Blood-pressure lowering"
      },
      {
        "id": "Ibuprofen",
        "label": "Ibuprofen",
        "group": "Pain / analgesia"
      },
      {
        "id": "InsulinGlargine",
        "label": "Insulin glargine",
        "group": "Glucose lowering"
      },
      {
        "id": "Ketoprofen",
        "label": "Ketoprofen",
        "group": "Pain / analgesia"
      },
      {
        "id": "Linagliptin",
        "label": "Linagliptin",
        "group": "Glucose lowering"
      },
      {
        "id": "Lisinopril",
        "label": "Lisinopril",
        "group": "Blood-pressure lowering"
      },
      {
        "id": "Losartan",
        "label": "Losartan",
        "group": "Blood-pressure lowering"
      },
      {
        "id": "Meloxicam",
        "label": "Meloxicam",
        "group": "Pain / analgesia"
      },
      {
        "id": "Metformin",
        "label": "Metformin",
        "group": "Glucose lowering"
      },
      {
        "id": "Naproxen",
        "label": "Naproxen",
        "group": "Pain / analgesia"
      },
      {
        "id": "Omeprazole",
        "label": "Omeprazole",
        "group": "Gastroprotection"
      },
      {
        "id": "Paracetamol",
        "label": "Paracetamol (acetaminophen)",
        "group": "Pain / analgesia"
      },
      {
        "id": "Sitagliptin",
        "label": "Sitagliptin",
        "group": "Glucose lowering"
      },
      {
        "id": "Valsartan",
        "label": "Valsartan",
        "group": "Blood-pressure lowering"
      }
    ],
    "conditions": [
      {
        "id": "CKD",
        "label": "Chronic kidney disease",
        "group": "Kidney disease"
      },
      {
        "id": "HTN",
        "label": "Hypertension",
        "group": "Cardiovascular disease"
      },
      {
        "id": "LD",
        "label": "Liver disorder",
        "group": "Liver disease"
      },
      {
        "id": "OA",
        "label": "Osteoarthritis",
        "group": "Musculoskeletal disease"
      },
      {
        "id": "PUD",
        "label": "Peptic ulcer disease",
        "group": "Gastrointestinal disorder"
      },
      {
        "id": "RA",
        "label": "Rheumatoid arthritis",
        "group": "Musculoskeletal disease"
      },
      {
        "id": "T2DM",
        "label": "Type 2 diabetes mellitus",
        "group": "Metabolic disease"
      }
    ]
  },
  "rules": [
    {
      "id": "R1",
      "title": "Metformin with eGFR < 30",
      "severity": "CONTRAINDICATED",
      "description": "Metformin is contraindicated in severe renal impairment (eGFR below 30 mL/min/1.73m2): metformin is renally excreted and accumulates, raising the risk of lactic acidosis.",
      "source": "Metformin hydrochloride tablets, film coated, prescribing information (Aurobindo Pharma; revised 07/2026; marketed since 2005; DailyMed setid 4ac6d01a-af26-44e7-ae2e-3618de0080aa): 4 Contraindications; 2.3 Renal Impairment; 8.6",
      "swrl": "Prescription(?rx) ^ forPatient(?rx,?p) ^ hasDrug(?rx,?d) ^ Biguanide(?d) ^ hasEGFR(?p,?e) ^ swrlb:lessThan(?e,30) -> UnsafePrescription(?rx)"
    },
    {
      "id": "R2",
      "title": "Metformin with 30 <= eGFR < 45",
      "severity": "WARNING",
      "description": "Starting metformin is not recommended at eGFR 30-45; if already taking it and eGFR falls below 45, reassess benefit and risk. The system cannot tell new from continuing therapy, so both get one warning.",
      "source": "Metformin hydrochloride tablets, film coated, prescribing information (Aurobindo Pharma; revised 07/2026; marketed since 2005; DailyMed setid 4ac6d01a-af26-44e7-ae2e-3618de0080aa): 2.3 Renal Impairment; 5.1 Lactic Acidosis",
      "swrl": "Prescription(?rx) ^ forPatient(?rx,?p) ^ hasDrug(?rx,?d) ^ Biguanide(?d) ^ hasEGFR(?p,?e) ^ swrlb:greaterThanOrEqual(?e,30) ^ swrlb:lessThan(?e,45) -> CautionPrescription(?rx)"
    },
    {
      "id": "R3",
      "title": "NSAID with peptic ulcer disease",
      "severity": "WARNING",
      "description": "NSAIDs, including COX-2 selective agents, raise the risk of GI bleeding, ulceration and perforation. With a history of peptic ulcer or GI bleeding, prescribe with extreme caution (more than 10-fold higher GI bleeding risk) and consider non-NSAID alternatives. Not a labeled contraindication.",
      "source": "Ibuprofen tablets prescribing information (Strides Pharma; revised 04/2021; DailyMed setid 2313f7c3-7291-48c8-b455-7cd41716fdb8): Boxed Warning; Warnings - Gastrointestinal Effects",
      "swrl": "Prescription(?rx) ^ forPatient(?rx,?p) ^ hasDrug(?rx,?d) ^ NSAID(?d) ^ hasCondition(?p,?c) ^ PepticUlcerDisease(?c) -> CautionPrescription(?rx)"
    },
    {
      "id": "R4",
      "title": "NSAID with CKD or eGFR < 30",
      "severity": "WARNING",
      "description": "NSAIDs reduce prostaglandin-dependent renal blood flow and can precipitate renal decompensation; not recommended in advanced renal disease. In CKD weigh benefit against harm and prefer non-nephrotoxic alternatives such as acetaminophen. Not a labeled contraindication.",
      "source": "Ibuprofen tablets prescribing information (Strides; revised 04/2021): Warnings - Renal Effects; Precautions - Advanced Renal Disease. KDIGO 2024 CKD Guideline, Kidney Int 2024;105(4S):S117-S314, Chapter 4, Practice Points 4.1.1 and 4.1.3, Table 31",
      "swrl": "Prescription(?rx) ^ forPatient(?rx,?p) ^ hasDrug(?rx,?d) ^ NSAID(?d) ^ hasCondition(?p,?c) ^ ChronicKidneyDisease(?c) -> CautionPrescription(?rx) ; second rule: ... ^ hasEGFR(?p,?e) ^ swrlb:lessThan(?e,30) -> CautionPrescription(?rx)"
    },
    {
      "id": "R5",
      "title": "Triple whammy: RAAS inhibitor + diuretic + NSAID",
      "severity": "WARNING",
      "description": "Concurrent ACE inhibitor or ARB, diuretic and NSAID is associated with a higher rate of acute kidney injury (rate ratio 1.31; 95% CI 1.12-1.53), highest in the first 30 days (1.82; 1.35-2.46). Vigilance and renal monitoring advised; not a contraindication.",
      "source": "Lapi F et al. BMJ 2013;346:e8525 (nested case-control, 487,372 antihypertensive users). Losartan potassium tablets prescribing information (Lupin; revised 06/2026; DailyMed setid e5886220-43b7-46e1-9034-5242ba245bd1): 7.3 NSAIDs",
      "swrl": "Prescription(?rx) ^ hasDrug(?rx,?a) ^ RAASInhibitor(?a) ^ hasDrug(?rx,?b) ^ Diuretic(?b) ^ hasDrug(?rx,?c) ^ NSAID(?c) -> CautionPrescription(?rx)"
    },
    {
      "id": "R6",
      "title": "RAAS inhibitor + NSAID without diuretic",
      "severity": "WARNING",
      "description": "NSAIDs can attenuate the antihypertensive effect of ACE inhibitors and ARBs and may worsen renal function in the elderly, volume-depleted or renally impaired; monitor blood pressure and renal function. Lapi 2013 found no significant AKI increase for this double combination, so the warning rests on labeling, not AKI epidemiology.",
      "source": "Ibuprofen tablets prescribing information (Strides; revised 04/2021): Drug Interactions - ACE-inhibitors; Warnings - Renal Effects. Losartan potassium tablets prescribing information (Lupin; revised 06/2026): 7.3 NSAIDs; 5.3 Renal Function Deterioration",
      "swrl": "Prescription(?rx) ^ hasDrug(?rx,?a) ^ RAASInhibitor(?a) ^ hasDrug(?rx,?c) ^ NSAID(?c) ^ [no Diuretic in ?rx - negation as failure, not expressible in SWRL] -> CautionPrescription(?rx)"
    },
    {
      "id": "R7",
      "title": "Paracetamol with liver disease or ALT > 120 U/L",
      "severity": "WARNING",
      "description": "Severe liver damage may occur above 4,000 mg per day, with other acetaminophen products or with heavy alcohol use; people with liver disease should ask a doctor before use. The ALT > 120 U/L trigger is a team assumption (3 x ULN of 40 U/L) to capture laboratory evidence of liver disease; it is not in the label.",
      "source": "Acetaminophen 500 mg tablets OTC Drug Facts (Medline Industries; SPL 06/2026; DailyMed setid fc5e6f2a-e813-0666-e053-6394a90a66a7): Liver warning; Ask a doctor before use if the user has liver disease",
      "swrl": "Prescription(?rx) ^ forPatient(?rx,?p) ^ hasDrug(?rx,?d) ^ NonNSAIDAnalgesic(?d) ^ hasALT(?p,?a) ^ swrlb:greaterThan(?a,120) -> CautionPrescription(?rx) ; second rule: ... ^ hasCondition(?p,?c) ^ LiverDisease(?c) -> CautionPrescription(?rx)"
    },
    {
      "id": "R8",
      "title": "Sitagliptin with eGFR < 45: dose adjustment",
      "severity": "INFO",
      "description": "Sitagliptin is mainly renally excreted (exposure about 2-fold at eGFR 30-45 and 4-fold in severe impairment): 50 mg daily at eGFR 30 to < 45, 25 mg daily below 30 including dialysis. Renal impairment is not a contraindication.",
      "source": "Sitagliptin tablets prescribing information (Zydus Lifesciences; revised 11/2026; DailyMed setid e5ac97e8-3a0b-4750-8e3f-337412570746): 2.2 Renal Impairment; 8.6; 12.3",
      "swrl": "Prescription(?rx) ^ forPatient(?rx,?p) ^ hasDrug(?rx,?d) ^ DPP4Inhibitor(?d) ^ sameAs(?d,Sitagliptin) ^ hasEGFR(?p,?e) ^ swrlb:lessThan(?e,45) -> DoseAdjustment(?rx)"
    },
    {
      "id": "R9",
      "title": "Metformin with liver disease or ALT > 120 U/L",
      "severity": "WARNING",
      "description": "Hepatic impairment reduces lactate clearance and has been associated with metformin-associated lactic acidosis; avoid metformin with clinical or laboratory evidence of hepatic disease. ALT > 120 U/L is the same team assumption as R7. Stated under Warnings and Use in Specific Populations, not Contraindications.",
      "source": "Metformin hydrochloride tablets, film coated, prescribing information (Aurobindo Pharma; revised 07/2026; marketed since 2005; DailyMed setid 4ac6d01a-af26-44e7-ae2e-3618de0080aa): Boxed Warning risk factors; 5.1 Lactic Acidosis - Hepatic impairment; 8.7 Hepatic Impairment",
      "swrl": "Prescription(?rx) ^ forPatient(?rx,?p) ^ hasDrug(?rx,?d) ^ Biguanide(?d) ^ hasCondition(?p,?c) ^ LiverDisease(?c) -> CautionPrescription(?rx) ; second rule: ... ^ hasALT(?p,?a) ^ swrlb:greaterThan(?a,120) -> CautionPrescription(?rx)"
    }
  ],
  "demoPatients": [
    {
      "id": "P01",
      "label": "Pasien 01",
      "description": "SAFE — TC-09: Metformin, eGFR 60, ALT 25",
      "input": {
        "conditions": [
          "T2DM"
        ],
        "drugs": [
          "Metformin"
        ],
        "egfr": 60.0,
        "alt": 25.0
      }
    },
    {
      "id": "P02",
      "label": "Pasien 02",
      "description": "UNSAFE (R1) — TC-01: CKD + T2DM, Metformin, eGFR 22",
      "input": {
        "conditions": [
          "CKD",
          "T2DM"
        ],
        "drugs": [
          "Metformin"
        ],
        "egfr": 22.0,
        "alt": 25.0
      }
    },
    {
      "id": "P03",
      "label": "Pasien 03",
      "description": "SAFE dengan R8 INFO — TC-19: Sitagliptin, eGFR 44,9",
      "input": {
        "conditions": [
          "T2DM"
        ],
        "drugs": [
          "Sitagliptin"
        ],
        "egfr": 44.9,
        "alt": 25.0
      }
    },
    {
      "id": "P04",
      "label": "Pasien 04",
      "description": "CAUTION (R4 + R5) — TC-23: CKD, Lisinopril + HCTZ + Ibuprofen",
      "input": {
        "conditions": [
          "CKD",
          "HTN",
          "RA"
        ],
        "drugs": [
          "Lisinopril",
          "Hydrochlorothiazide",
          "Ibuprofen"
        ],
        "egfr": 42.0,
        "alt": 25.0
      }
    }
  ],
  "scenarios": [
    {
      "id": "DEMO-P01",
      "label": "Pasien 01 (TC-09)",
      "description": "SAFE — Metformin eGFR 60/ALT 25, tanpa alert.",
      "input": {
        "conditions": [
          "T2DM"
        ],
        "drugs": [
          "Metformin"
        ],
        "egfr": 60.0,
        "alt": 25.0
      },
      "response": {
        "status": "SAFE",
        "alerts": [],
        "alternatives": [],
        "missing_data": []
      }
    },
    {
      "id": "DEMO-P02",
      "label": "Pasien 02 (TC-01)",
      "description": "UNSAFE — R1 Metformin eGFR 22; alternatif sekelas.",
      "input": {
        "conditions": [
          "CKD",
          "T2DM"
        ],
        "drugs": [
          "Metformin"
        ],
        "egfr": 22.0,
        "alt": 25.0
      },
      "response": {
        "status": "UNSAFE",
        "alerts": [
          {
            "rule": "R1",
            "severity": "CONTRAINDICATED",
            "drugs": [
              "Metformin"
            ],
            "title": "Metformin with eGFR < 30",
            "rationale": "Metformin is contraindicated in severe renal impairment (eGFR below 30 mL/min/1.73m2): metformin is renally excreted and accumulates, raising the risk of lactic acidosis.",
            "source": "Metformin hydrochloride tablets, film coated, prescribing information (Aurobindo Pharma; revised 07/2026; marketed since 2005; DailyMed setid 4ac6d01a-af26-44e7-ae2e-3618de0080aa): 4 Contraindications; 2.3 Renal Impairment; 8.6"
          }
        ],
        "alternatives": [
          {
            "replaces": "Metformin",
            "candidates": [
              {
                "drug": "InsulinGlargine",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Linagliptin",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Sitagliptin",
                "verdict": "SAFE_WITH_NOTE",
                "notes": [
                  "R8"
                ]
              }
            ],
            "remaining_alerts": []
          }
        ],
        "missing_data": []
      }
    },
    {
      "id": "DEMO-P03",
      "label": "Pasien 03 (TC-19)",
      "description": "SAFE dengan R8 INFO — Sitagliptin eGFR 44,9; dosis perlu disesuaikan.",
      "input": {
        "conditions": [
          "T2DM"
        ],
        "drugs": [
          "Sitagliptin"
        ],
        "egfr": 44.9,
        "alt": 25.0
      },
      "response": {
        "status": "SAFE",
        "alerts": [
          {
            "rule": "R8",
            "severity": "INFO",
            "drugs": [
              "Sitagliptin"
            ],
            "title": "Sitagliptin with eGFR < 45: dose adjustment",
            "rationale": "Sitagliptin is mainly renally excreted (exposure about 2-fold at eGFR 30-45 and 4-fold in severe impairment): 50 mg daily at eGFR 30 to < 45, 25 mg daily below 30 including dialysis. Renal impairment is not a contraindication.",
            "source": "Sitagliptin tablets prescribing information (Zydus Lifesciences; revised 11/2026; DailyMed setid e5ac97e8-3a0b-4750-8e3f-337412570746): 2.2 Renal Impairment; 8.6; 12.3"
          }
        ],
        "alternatives": [
          {
            "replaces": "Sitagliptin",
            "candidates": [
              {
                "drug": "InsulinGlargine",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Linagliptin",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Metformin",
                "verdict": "REJECTED",
                "notes": [
                  "R2"
                ]
              }
            ],
            "remaining_alerts": []
          }
        ],
        "missing_data": []
      }
    },
    {
      "id": "DEMO-P04",
      "label": "Pasien 04 (TC-23)",
      "description": "CAUTION — R4 + R5; alternatif dan sisa alert.",
      "input": {
        "conditions": [
          "CKD",
          "HTN",
          "RA"
        ],
        "drugs": [
          "Lisinopril",
          "Hydrochlorothiazide",
          "Ibuprofen"
        ],
        "egfr": 42.0,
        "alt": 25.0
      },
      "response": {
        "status": "CAUTION",
        "alerts": [
          {
            "rule": "R4",
            "severity": "WARNING",
            "drugs": [
              "Ibuprofen"
            ],
            "title": "NSAID with CKD or eGFR < 30",
            "rationale": "NSAIDs reduce prostaglandin-dependent renal blood flow and can precipitate renal decompensation; not recommended in advanced renal disease. In CKD weigh benefit against harm and prefer non-nephrotoxic alternatives such as acetaminophen. Not a labeled contraindication.",
            "source": "Ibuprofen tablets prescribing information (Strides; revised 04/2021): Warnings - Renal Effects; Precautions - Advanced Renal Disease. KDIGO 2024 CKD Guideline, Kidney Int 2024;105(4S):S117-S314, Chapter 4, Practice Points 4.1.1 and 4.1.3, Table 31"
          },
          {
            "rule": "R5",
            "severity": "WARNING",
            "drugs": [
              "Lisinopril",
              "Hydrochlorothiazide",
              "Ibuprofen"
            ],
            "title": "Triple whammy: RAAS inhibitor + diuretic + NSAID",
            "rationale": "Concurrent ACE inhibitor or ARB, diuretic and NSAID is associated with a higher rate of acute kidney injury (rate ratio 1.31; 95% CI 1.12-1.53), highest in the first 30 days (1.82; 1.35-2.46). Vigilance and renal monitoring advised; not a contraindication.",
            "source": "Lapi F et al. BMJ 2013;346:e8525 (nested case-control, 487,372 antihypertensive users). Losartan potassium tablets prescribing information (Lupin; revised 06/2026; DailyMed setid e5886220-43b7-46e1-9034-5242ba245bd1): 7.3 NSAIDs"
          }
        ],
        "alternatives": [
          {
            "replaces": "Lisinopril",
            "candidates": [
              {
                "drug": "Amlodipine",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Furosemide",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Enalapril",
                "verdict": "REJECTED",
                "notes": [
                  "R5"
                ]
              },
              {
                "drug": "Losartan",
                "verdict": "REJECTED",
                "notes": [
                  "R5"
                ]
              },
              {
                "drug": "Valsartan",
                "verdict": "REJECTED",
                "notes": [
                  "R5"
                ]
              }
            ],
            "remaining_alerts": [
              {
                "rule": "R4",
                "drugs": [
                  "Ibuprofen"
                ]
              }
            ]
          },
          {
            "replaces": "Hydrochlorothiazide",
            "candidates": [
              {
                "drug": "Amlodipine",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Enalapril",
                "verdict": "REJECTED",
                "notes": [
                  "R6"
                ]
              },
              {
                "drug": "Furosemide",
                "verdict": "REJECTED",
                "notes": [
                  "R5"
                ]
              },
              {
                "drug": "Losartan",
                "verdict": "REJECTED",
                "notes": [
                  "R6"
                ]
              },
              {
                "drug": "Valsartan",
                "verdict": "REJECTED",
                "notes": [
                  "R6"
                ]
              }
            ],
            "remaining_alerts": [
              {
                "rule": "R4",
                "drugs": [
                  "Ibuprofen"
                ]
              },
              {
                "rule": "R6",
                "drugs": [
                  "Lisinopril",
                  "Ibuprofen"
                ]
              }
            ]
          },
          {
            "replaces": "Ibuprofen",
            "candidates": [
              {
                "drug": "Paracetamol",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Celecoxib",
                "verdict": "REJECTED",
                "notes": [
                  "R4",
                  "R5"
                ]
              },
              {
                "drug": "Ketoprofen",
                "verdict": "REJECTED",
                "notes": [
                  "R4",
                  "R5"
                ]
              },
              {
                "drug": "Meloxicam",
                "verdict": "REJECTED",
                "notes": [
                  "R4",
                  "R5"
                ]
              },
              {
                "drug": "Naproxen",
                "verdict": "REJECTED",
                "notes": [
                  "R4",
                  "R5"
                ]
              }
            ],
            "remaining_alerts": []
          }
        ],
        "missing_data": []
      }
    },
    {
      "id": "DEMO-B30",
      "label": "Batas eGFR 30 (TC-14)",
      "description": "CAUTION — R2 muncul, R1 tidak.",
      "input": {
        "conditions": [
          "T2DM"
        ],
        "drugs": [
          "Metformin"
        ],
        "egfr": 30.0,
        "alt": 25.0
      },
      "response": {
        "status": "CAUTION",
        "alerts": [
          {
            "rule": "R2",
            "severity": "WARNING",
            "drugs": [
              "Metformin"
            ],
            "title": "Metformin with 30 <= eGFR < 45",
            "rationale": "Starting metformin is not recommended at eGFR 30-45; if already taking it and eGFR falls below 45, reassess benefit and risk. The system cannot tell new from continuing therapy, so both get one warning.",
            "source": "Metformin hydrochloride tablets, film coated, prescribing information (Aurobindo Pharma; revised 07/2026; marketed since 2005; DailyMed setid 4ac6d01a-af26-44e7-ae2e-3618de0080aa): 2.3 Renal Impairment; 5.1 Lactic Acidosis"
          }
        ],
        "alternatives": [
          {
            "replaces": "Metformin",
            "candidates": [
              {
                "drug": "InsulinGlargine",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Linagliptin",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Sitagliptin",
                "verdict": "SAFE_WITH_NOTE",
                "notes": [
                  "R8"
                ]
              }
            ],
            "remaining_alerts": []
          }
        ],
        "missing_data": []
      }
    },
    {
      "id": "DEMO-MISS-EGFR",
      "label": "Pasien 02 tanpa eGFR",
      "description": "Null bukan nol: missing_data egfr, status SAFE.",
      "input": {
        "conditions": [
          "CKD",
          "T2DM"
        ],
        "drugs": [
          "Metformin"
        ],
        "egfr": null,
        "alt": 25.0
      },
      "response": {
        "status": "SAFE",
        "alerts": [],
        "alternatives": [],
        "missing_data": [
          "egfr"
        ]
      }
    },
    {
      "id": "DEMO-MISS-BOTH",
      "label": "Metformin, lab kosong (TC-25)",
      "description": "Tanpa eGFR dan ALT: missing_data keduanya.",
      "input": {
        "conditions": [
          "T2DM"
        ],
        "drugs": [
          "Metformin"
        ],
        "egfr": null,
        "alt": null
      },
      "response": {
        "status": "SAFE",
        "alerts": [],
        "alternatives": [],
        "missing_data": [
          "egfr",
          "alt"
        ]
      }
    },
    {
      "id": "DEMO-R9",
      "label": "R9 Metformin + ALT 120,1 (TC-17)",
      "description": "CAUTION — R9 WARNING; ALT di atas 120.",
      "input": {
        "conditions": [
          "T2DM"
        ],
        "drugs": [
          "Metformin"
        ],
        "egfr": 90.0,
        "alt": 120.1
      },
      "response": {
        "status": "CAUTION",
        "alerts": [
          {
            "rule": "R9",
            "severity": "WARNING",
            "drugs": [
              "Metformin"
            ],
            "title": "Metformin with liver disease or ALT > 120 U/L",
            "rationale": "Hepatic impairment reduces lactate clearance and has been associated with metformin-associated lactic acidosis; avoid metformin with clinical or laboratory evidence of hepatic disease. ALT > 120 U/L is the same team assumption as R7. Stated under Warnings and Use in Specific Populations, not Contraindications.",
            "source": "Metformin hydrochloride tablets, film coated, prescribing information (Aurobindo Pharma; revised 07/2026; marketed since 2005; DailyMed setid 4ac6d01a-af26-44e7-ae2e-3618de0080aa): Boxed Warning risk factors; 5.1 Lactic Acidosis - Hepatic impairment; 8.7 Hepatic Impairment"
          }
        ],
        "alternatives": [
          {
            "replaces": "Metformin",
            "candidates": [
              {
                "drug": "InsulinGlargine",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Linagliptin",
                "verdict": "SAFE",
                "notes": []
              },
              {
                "drug": "Sitagliptin",
                "verdict": "SAFE",
                "notes": []
              }
            ],
            "remaining_alerts": []
          }
        ],
        "missing_data": []
      }
    }
  ]
};
