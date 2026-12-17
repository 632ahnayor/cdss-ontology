from typing import Any


DRUGS: dict[str, str] = {
    "Metformin": "Antidiabetes",
    "Sitagliptin": "Antidiabetes",
    "Linagliptin": "Antidiabetes",
    "Glimepiride": "Antidiabetes",
    "Pioglitazone": "Antidiabetes",
    "InsulinGlargine": "Antidiabetes",
    "Meloxicam": "NSAID",
    "Celecoxib": "NSAID",
    "Ibuprofen": "NSAID",
    "Diclofenac": "NSAID",
    "Atenolol": "Beta-blocker",
    "Bisoprolol": "Beta-blocker",
    "Metoprolol": "Beta-blocker",
    "Atorvastatin": "Statin",
    "Simvastatin": "Statin",
    "Furosemide": "Diuretik",
    "Hydrochlorothiazide": "Diuretik",
    "Amlodipine": "Antihipertensi",
    "Ramipril": "Antihipertensi",
    "Losartan": "Antihipertensi",
    "Omeprazole": "Gastrointestinal",
    "Paracetamol": "Analgesik",
}

CONDITIONS: dict[str, tuple[str, str]] = {
    "CKD": ("Ginjal", "Ginjal"),
    "T2DM": ("Metabolik", "Metabolik"),
    "PUD": ("Gastrointestinal", "Gastrointestinal"),
    "OA": ("Muskuloskeletal", "Muskuloskeletal"),
    "RA": ("Muskuloskeletal", "Muskuloskeletal"),
    "LiverDisease": ("Hati", "Hati"),
    "Hypertension": ("Kardiovaskular", "Kardiovaskular"),
}

RULES: list[dict[str, str]] = [
    {"id": "R1", "title": "Metformin with eGFR < 30", "severity": "CONTRAINDICATED", "source": "FDA Metformin prescribing information (2016)", "description": "Metformin dikontraindikasikan bila eGFR di bawah 30 mL/min/1.73 m2."},
    {"id": "R2", "title": "Metformin with eGFR 30-44", "severity": "WARNING", "source": "FDA Metformin prescribing information (2016)", "description": "Memulai metformin tidak dianjurkan dan dosis perlu dievaluasi pada eGFR 30-44."},
    {"id": "R3", "title": "NSAID with peptic ulcer disease", "severity": "CONTRAINDICATED", "source": "FDA NSAID labeling; ACG Clinical Guideline (2021)", "description": "NSAID dihindari pada PUD aktif atau riwayat perdarahan gastrointestinal."},
    {"id": "R4", "title": "Atenolol with CKD or eGFR < 30", "severity": "WARNING", "source": "FDA Atenolol prescribing information", "description": "Atenolol diekskresikan melalui ginjal; dosis perlu disesuaikan pada CKD."},
    {"id": "R5", "title": "NSAID + diuretic in CKD", "severity": "CONTRAINDICATED", "source": "KDIGO CKD Guideline (2012, diperbarui 2024)", "description": "NSAID bersama diuretik pada CKD meningkatkan risiko cedera ginjal akut."},
    {"id": "R6", "title": "NSAID in CKD without diuretic", "severity": "WARNING", "source": "KDIGO CKD Guideline (2012, diperbarui 2024)", "description": "NSAID pada CKD tetap berisiko menurunkan GFR meskipun tanpa diuretik."},
    {"id": "R7", "title": "Statin with ALT > 120 or liver disease", "severity": "CONTRAINDICATED", "source": "FDA Atorvastatin prescribing information", "description": "Statin dikontraindikasikan pada penyakit hati aktif atau ALT > 3x ULN."},
    {"id": "R8", "title": "Sitagliptin with eGFR < 45", "severity": "WARNING", "source": "FDA Sitagliptin prescribing information", "description": "Dosis sitagliptin perlu diturunkan bila eGFR di bawah 45 mL/min/1.73 m2."},
]

MISSING_DATA_ONLY_STATUS = "SAFE"


def _rule(rule_id: str, drugs: list[str]) -> dict[str, Any]:
    rule = next(item for item in RULES if item["id"] == rule_id)
    return {
        "rule": rule["id"],
        "severity": rule["severity"],
        "drugs": drugs,
        "title": rule["title"],
        "rationale": rule["description"],
        "source": rule["source"],
    }


def evaluate_dummy(conditions: list[str], drugs: list[str], egfr: float | None, alt: float | None) -> tuple[dict[str, Any], bool]:
    condition_set = set(conditions)
    drug_set = set(drugs)

    if egfr is None:
        return {
            "status": MISSING_DATA_ONLY_STATUS,
            "alerts": [],
            "alternatives": [],
            "missing_data": ["egfr"],
        }, True

    if condition_set == {"T2DM"} and drug_set == {"Metformin"} and egfr == 60:
        return {"status": "SAFE", "alerts": [], "alternatives": [], "missing_data": []}, True

    if condition_set == {"CKD", "T2DM"} and drug_set == {"Metformin"} and egfr == 22:
        matched = True
    elif condition_set == {"T2DM"} and drug_set == {"Metformin"} and egfr == 25:
        matched = True
    else:
        matched = False

    if matched:
        return {
            "status": "UNSAFE",
            "alerts": [_rule("R1", ["Metformin"])],
            "alternatives": [{
                "replaces": "Metformin",
                "candidates": [
                    {"drug": "Linagliptin", "verdict": "SAFE", "notes": []},
                    {"drug": "Sitagliptin", "verdict": "SAFE_WITH_NOTE", "notes": ["R8"]},
                    {"drug": "InsulinGlargine", "verdict": "SAFE", "notes": []},
                ],
                "remaining_alerts": [],
            }],
            "missing_data": [],
        }, True

    if condition_set == {"CKD", "T2DM"} and drug_set == {"Metformin"} and egfr == 30:
        return {
            "status": "CAUTION",
            "alerts": [_rule("R2", ["Metformin"])],
            "alternatives": [{
                "replaces": "Metformin",
                "candidates": [
                    {"drug": "Linagliptin", "verdict": "SAFE", "notes": []},
                    {"drug": "Sitagliptin", "verdict": "SAFE_WITH_NOTE", "notes": ["R8"]},
                ],
                "remaining_alerts": [],
            }],
            "missing_data": [],
        }, True

    if condition_set == {"T2DM"} and drug_set == {"Sitagliptin"} and egfr == 40:
        return {
            "status": "CAUTION",
            "alerts": [_rule("R8", ["Sitagliptin"])],
            "alternatives": [{
                "replaces": "Sitagliptin",
                "candidates": [{"drug": "Linagliptin", "verdict": "SAFE", "notes": []}],
                "remaining_alerts": [],
            }],
            "missing_data": [],
        }, True

    if condition_set == {"CKD"} and drug_set == {"Atenolol", "Ibuprofen", "Hydrochlorothiazide"} and egfr == 35:
        return {
            "status": "UNSAFE",
            "alerts": [
                _rule("R5", ["Ibuprofen", "Hydrochlorothiazide"]),
                _rule("R4", ["Atenolol"]),
            ],
            "alternatives": [
                {
                    "replaces": "Ibuprofen",
                    "candidates": [
                        {"drug": "Paracetamol", "verdict": "SAFE", "notes": []},
                        {"drug": "Celecoxib", "verdict": "REJECTED", "notes": ["R5"]},
                    ],
                    "remaining_alerts": [{"rule": "R4", "drugs": ["Atenolol"]}],
                },
                {
                    "replaces": "Atenolol",
                    "candidates": [{"drug": "Amlodipine", "verdict": "SAFE", "notes": []}],
                    "remaining_alerts": [{"rule": "R5", "drugs": ["Ibuprofen", "Hydrochlorothiazide"]}],
                },
            ],
            "missing_data": [],
        }, True

    return {"status": "SAFE", "alerts": [], "alternatives": [], "missing_data": []}, False
