from typing import Any

from app.store import get_rules


MISSING_DATA_ONLY_STATUS = "SAFE"

SCENARIOS: dict[tuple[frozenset[str], frozenset[str], float | None, float | None], dict[str, Any]] = {
    (frozenset({"T2DM"}), frozenset({"Metformin"}), 90, 25): {
        "alerts": [],
        "alternatives": [],
        "missing_data": [],
    },
    (frozenset({"CKD", "T2DM"}), frozenset({"Metformin"}), 22, 25): {
        "alerts": [{"rule": "R1", "drugs": ["Metformin"]}],
        "alternatives": [{
            "replaces": "Metformin",
            "candidates": [
                {"drug": "InsulinGlargine", "verdict": "SAFE", "notes": []},
                {"drug": "Linagliptin", "verdict": "SAFE", "notes": []},
                {"drug": "Sitagliptin", "verdict": "SAFE_WITH_NOTE", "notes": ["R8"]},
            ],
            "remaining_alerts": [],
        }],
        "missing_data": [],
    },
    (frozenset({"CKD", "T2DM"}), frozenset({"Metformin"}), 30, 25): {
        "alerts": [{"rule": "R2", "drugs": ["Metformin"]}],
        "alternatives": [{
            "replaces": "Metformin",
            "candidates": [
                {"drug": "InsulinGlargine", "verdict": "SAFE", "notes": []},
                {"drug": "Linagliptin", "verdict": "SAFE", "notes": []},
                {"drug": "Sitagliptin", "verdict": "SAFE_WITH_NOTE", "notes": ["R8"]},
            ],
            "remaining_alerts": [],
        }],
        "missing_data": [],
    },
    (frozenset({"T2DM"}), frozenset({"Sitagliptin"}), 40, 25): {
        "alerts": [{"rule": "R8", "drugs": ["Sitagliptin"]}],
        "alternatives": [{
            "replaces": "Sitagliptin",
            "candidates": [
                {"drug": "InsulinGlargine", "verdict": "SAFE", "notes": []},
                {"drug": "Linagliptin", "verdict": "SAFE", "notes": []},
                {"drug": "Metformin", "verdict": "REJECTED", "notes": ["R2"]},
            ],
            "remaining_alerts": [],
        }],
        "missing_data": [],
    },
    (frozenset({"T2DM", "LD"}), frozenset({"Metformin"}), 90, None): {
        "alerts": [{"rule": "R9", "drugs": ["Metformin"]}],
        "alternatives": [{
            "replaces": "Metformin",
            "candidates": [
                {"drug": "InsulinGlargine", "verdict": "SAFE", "notes": []},
                {"drug": "Linagliptin", "verdict": "SAFE", "notes": []},
                {"drug": "Sitagliptin", "verdict": "SAFE", "notes": []},
            ],
            "remaining_alerts": [],
        }],
        "missing_data": [],
    },
    (frozenset({"T2DM"}), frozenset({"Metformin"}), None, 25): {
        "alerts": [],
        "alternatives": [],
        "missing_data": ["egfr"],
    },
    (
        frozenset({"CKD", "HTN", "RA"}),
        frozenset({"Lisinopril", "Hydrochlorothiazide", "Ibuprofen"}),
        42,
        25,
    ): {
        "alerts": [
            {"rule": "R4", "drugs": ["Ibuprofen"]},
            {"rule": "R5", "drugs": ["Lisinopril", "Hydrochlorothiazide", "Ibuprofen"]},
        ],
        "alternatives": [
            {
                "replaces": "Lisinopril",
                "candidates": [
                    {"drug": "Amlodipine", "verdict": "SAFE", "notes": []},
                    {"drug": "Furosemide", "verdict": "SAFE", "notes": []},
                    {"drug": "Enalapril", "verdict": "REJECTED", "notes": ["R5"]},
                    {"drug": "Losartan", "verdict": "REJECTED", "notes": ["R5"]},
                    {"drug": "Valsartan", "verdict": "REJECTED", "notes": ["R5"]},
                ],
                "remaining_alerts": [{"rule": "R4", "drugs": ["Ibuprofen"]}],
            },
            {
                "replaces": "Hydrochlorothiazide",
                "candidates": [
                    {"drug": "Amlodipine", "verdict": "SAFE", "notes": []},
                    {"drug": "Enalapril", "verdict": "REJECTED", "notes": ["R6"]},
                    {"drug": "Furosemide", "verdict": "REJECTED", "notes": ["R5"]},
                    {"drug": "Losartan", "verdict": "REJECTED", "notes": ["R6"]},
                    {"drug": "Valsartan", "verdict": "REJECTED", "notes": ["R6"]},
                ],
                "remaining_alerts": [
                    {"rule": "R4", "drugs": ["Ibuprofen"]},
                    {"rule": "R6", "drugs": ["Lisinopril", "Ibuprofen"]},
                ],
            },
            {
                "replaces": "Ibuprofen",
                "candidates": [
                    {"drug": "Paracetamol", "verdict": "SAFE", "notes": []},
                    {"drug": "Celecoxib", "verdict": "REJECTED", "notes": ["R4", "R5"]},
                    {"drug": "Ketoprofen", "verdict": "REJECTED", "notes": ["R4", "R5"]},
                    {"drug": "Meloxicam", "verdict": "REJECTED", "notes": ["R4", "R5"]},
                    {"drug": "Naproxen", "verdict": "REJECTED", "notes": ["R4", "R5"]},
                ],
                "remaining_alerts": [],
            },
        ],
        "missing_data": [],
    },
}


def _rule(rule_id: str, drugs: list[str]) -> dict[str, Any]:
    rule = next(item for item in get_rules() if item["id"] == rule_id)
    return {
        "rule": rule_id,
        "severity": rule["severity"],
        "drugs": drugs,
        "title": rule["title"],
        "rationale": rule["description"],
        "source": rule["source"],
    }


def _status(alerts: list[dict[str, Any]]) -> str:
    severities = {alert["severity"] for alert in alerts}
    if "CONTRAINDICATED" in severities:
        return "UNSAFE"
    if "WARNING" in severities:
        return "CAUTION"
    return "SAFE"


def evaluate_dummy(
    conditions: list[str],
    drugs: list[str],
    egfr: float | None,
    alt: float | None,
) -> tuple[dict[str, Any], bool]:
    key = (
        frozenset(conditions),
        frozenset(drugs),
        egfr,
        alt,
    )
    scenario = SCENARIOS.get(key)
    if scenario is None:
        return {
            "status": "SAFE",
            "alerts": [],
            "alternatives": [],
            "missing_data": [],
        }, False

    alerts = [
        _rule(alert["rule"], alert["drugs"])
        for alert in scenario["alerts"]
    ]
    alerts.sort(key=lambda item: (-{"CONTRAINDICATED": 3, "WARNING": 2, "INFO": 1}[item["severity"]], int(item["rule"][1:])))

    alternatives = []
    for alternative in scenario["alternatives"]:
        candidates = sorted(
            alternative["candidates"],
            key=lambda item: (
                {"SAFE": 0, "SAFE_WITH_NOTE": 1, "REJECTED": 2}[item["verdict"]],
                item["drug"],
            ),
        )
        alternatives.append({
            "replaces": alternative["replaces"],
            "candidates": candidates,
            "remaining_alerts": alternative["remaining_alerts"],
        })

    status = _status(alerts)
    if status == "SAFE" and scenario["missing_data"]:
        status = MISSING_DATA_ONLY_STATUS

    return {
        "status": status,
        "alerts": alerts,
        "alternatives": alternatives,
        "missing_data": scenario["missing_data"],
    }, True
