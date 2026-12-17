import os

from fastapi.testclient import TestClient

from app.main import app
from app.store import get_rules


client = TestClient(app)
os.environ["CDSS_DUMMY"] = "1"


def evaluate(payload):
    os.environ["CDSS_DUMMY"] = "1"
    return client.post("/api/evaluate", json=payload)


def rule_map():
    return {rule["id"]: rule for rule in get_rules()}


def expected_alert(rule_id, drugs):
    rule = rule_map()[rule_id]
    return {
        "rule": rule_id,
        "severity": rule["severity"],
        "drugs": drugs,
        "title": rule["title"],
        "rationale": rule["description"],
        "source": rule["source"],
    }


SCENARIOS = [
    {
        "input": {"conditions": ["T2DM"], "drugs": ["Metformin"], "egfr": 90, "alt": 25},
        "status": "SAFE",
        "alerts": [],
        "alternatives": [],
        "missing_data": [],
    },
    {
        "input": {"conditions": ["CKD", "T2DM"], "drugs": ["Metformin"], "egfr": 22, "alt": 25},
        "status": "UNSAFE",
        "alerts": [("R1", ["Metformin"])],
        "alternatives": [{
            "replaces": "Metformin",
            "candidates": [
                ("InsulinGlargine", "SAFE", []),
                ("Linagliptin", "SAFE", []),
                ("Sitagliptin", "SAFE_WITH_NOTE", ["R8"]),
            ],
            "remaining_alerts": [],
        }],
        "missing_data": [],
    },
    {
        "input": {"conditions": ["CKD", "T2DM"], "drugs": ["Metformin"], "egfr": 30, "alt": 25},
        "status": "CAUTION",
        "alerts": [("R2", ["Metformin"])],
        "alternatives": [{
            "replaces": "Metformin",
            "candidates": [
                ("InsulinGlargine", "SAFE", []),
                ("Linagliptin", "SAFE", []),
                ("Sitagliptin", "SAFE_WITH_NOTE", ["R8"]),
            ],
            "remaining_alerts": [],
        }],
        "missing_data": [],
    },
    {
        "input": {"conditions": ["T2DM"], "drugs": ["Sitagliptin"], "egfr": 40, "alt": 25},
        "status": "SAFE",
        "alerts": [("R8", ["Sitagliptin"])],
        "alternatives": [{
            "replaces": "Sitagliptin",
            "candidates": [
                ("InsulinGlargine", "SAFE", []),
                ("Linagliptin", "SAFE", []),
                ("Metformin", "REJECTED", ["R2"]),
            ],
            "remaining_alerts": [],
        }],
        "missing_data": [],
    },
    {
        "input": {"conditions": ["T2DM", "LD"], "drugs": ["Metformin"], "egfr": 90, "alt": None},
        "status": "CAUTION",
        "alerts": [("R9", ["Metformin"])],
        "alternatives": [{
            "replaces": "Metformin",
            "candidates": [
                ("InsulinGlargine", "SAFE", []),
                ("Linagliptin", "SAFE", []),
                ("Sitagliptin", "SAFE", []),
            ],
            "remaining_alerts": [],
        }],
        "missing_data": [],
    },
    {
        "input": {"conditions": ["T2DM"], "drugs": ["Metformin"], "egfr": None, "alt": 25},
        "status": "SAFE",
        "alerts": [],
        "alternatives": [],
        "missing_data": ["egfr"],
    },
    {
        "input": {
            "conditions": ["CKD", "HTN", "RA"],
            "drugs": ["Lisinopril", "Hydrochlorothiazide", "Ibuprofen"],
            "egfr": 42,
            "alt": 25,
        },
        "status": "CAUTION",
        "alerts": [
            ("R4", ["Ibuprofen"]),
            ("R5", ["Lisinopril", "Hydrochlorothiazide", "Ibuprofen"]),
        ],
        "alternatives": [
            {
                "replaces": "Lisinopril",
                "candidates": [
                    ("Amlodipine", "SAFE", []),
                    ("Furosemide", "SAFE", []),
                    ("Enalapril", "REJECTED", ["R5"]),
                    ("Losartan", "REJECTED", ["R5"]),
                    ("Valsartan", "REJECTED", ["R5"]),
                ],
                "remaining_alerts": [("R4", ["Ibuprofen"])],
            },
            {
                "replaces": "Hydrochlorothiazide",
                "candidates": [
                    ("Amlodipine", "SAFE", []),
                    ("Enalapril", "REJECTED", ["R6"]),
                    ("Furosemide", "REJECTED", ["R5"]),
                    ("Losartan", "REJECTED", ["R6"]),
                    ("Valsartan", "REJECTED", ["R6"]),
                ],
                "remaining_alerts": [
                    ("R4", ["Ibuprofen"]),
                    ("R6", ["Lisinopril", "Ibuprofen"]),
                ],
            },
            {
                "replaces": "Ibuprofen",
                "candidates": [
                    ("Paracetamol", "SAFE", []),
                    ("Celecoxib", "REJECTED", ["R4", "R5"]),
                    ("Ketoprofen", "REJECTED", ["R4", "R5"]),
                    ("Meloxicam", "REJECTED", ["R4", "R5"]),
                    ("Naproxen", "REJECTED", ["R4", "R5"]),
                ],
                "remaining_alerts": [],
            },
        ],
        "missing_data": [],
    },
]


def expected_response(scenario):
    alerts = [expected_alert(rule_id, drugs) for rule_id, drugs in scenario["alerts"]]
    alternatives = []
    for group in scenario["alternatives"]:
        alternatives.append({
            "replaces": group["replaces"],
            "candidates": [
                {"drug": drug, "verdict": verdict, "notes": notes}
                for drug, verdict, notes in group["candidates"]
            ],
            "remaining_alerts": [
                {"rule": rule_id, "drugs": drugs}
                for rule_id, drugs in group["remaining_alerts"]
            ],
        })
    return {
        "status": scenario["status"],
        "alerts": alerts,
        "alternatives": alternatives,
        "missing_data": scenario["missing_data"],
    }


def test_root_contains_cdss():
    response = client.get("/")
    assert response.status_code == 200
    assert "CDSS" in response.text


def test_catalog_from_ontology():
    response = client.get("/api/catalog")
    assert response.status_code == 200
    body = response.json()
    assert len(body["drugs"]) == 20
    assert {item["id"] for item in body["drugs"]} == {
        "Amlodipine", "Atenolol", "Celecoxib", "Enalapril", "Furosemide",
        "Glibenclamide", "Hydrochlorothiazide", "Ibuprofen", "InsulinGlargine",
        "Ketoprofen", "Linagliptin", "Lisinopril", "Losartan", "Meloxicam",
        "Metformin", "Naproxen", "Omeprazole", "Paracetamol", "Sitagliptin",
        "Valsartan",
    }
    assert all(item["group"] for item in body["drugs"])
    assert [item["id"] for item in body["conditions"]] == ["CKD", "HTN", "LD", "OA", "PUD", "RA", "T2DM"]
    assert next(item for item in body["conditions"] if item["id"] == "CKD")["label"] == "Chronic kidney disease"


def test_rules_from_ontology():
    response = client.get("/api/rules")
    assert response.status_code == 200
    rules = response.json()
    assert [rule["id"] for rule in rules] == [f"R{i}" for i in range(1, 10)]
    assert all({"id", "title", "severity", "description", "source"} <= set(rule) for rule in rules)
    assert rules[0]["severity"] == "CONTRAINDICATED"
    assert rules[7]["severity"] == "INFO"
    assert all(rule["severity"] == "WARNING" for rule in rules[1:7])
    assert rules[8]["severity"] == "WARNING"


def test_all_v21_scenarios():
    for scenario in SCENARIOS:
        response = evaluate(scenario["input"])
        assert response.status_code == 200
        assert response.headers["X-CDSS-Dummy"] == "true"
        assert response.json() == expected_response(scenario)


def test_unmatched_scenario():
    response = evaluate({
        "conditions": ["HTN"],
        "drugs": ["Losartan"],
        "egfr": 80,
        "alt": 25,
    })
    assert response.status_code == 200
    assert response.headers["X-CDSS-Dummy-Match"] == "unmatched"
    assert response.json() == {
        "status": "SAFE",
        "alerts": [],
        "alternatives": [],
        "missing_data": [],
    }


def assert_unprocessable(response, *, unknown_drugs=None, unknown_conditions=None):
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert set(detail) == {"message", "unknown_drugs", "unknown_conditions", "errors"}
    assert detail["unknown_drugs"] == (unknown_drugs or [])
    assert detail["unknown_conditions"] == (unknown_conditions or [])


def test_empty_drugs_422():
    response = evaluate({"conditions": [], "drugs": [], "egfr": 60, "alt": None})
    assert_unprocessable(response)
    assert response.json()["detail"]["errors"] == []


def test_unknown_ids_422():
    for payload, unknown_drugs, unknown_conditions in [
        (
            {"conditions": [], "drugs": ["UnknownDrug"], "egfr": 60, "alt": None},
            ["UnknownDrug"],
            [],
        ),
        (
            {"conditions": ["UnknownCondition"], "drugs": ["Metformin"], "egfr": 60, "alt": None},
            [],
            ["UnknownCondition"],
        ),
        (
            {"conditions": ["LiverDisease", "Hypertension"], "drugs": ["Metformin"], "egfr": 60, "alt": None},
            [],
            ["Hypertension", "LiverDisease"],
        ),
    ]:
        response = evaluate(payload)
        assert_unprocessable(
            response,
            unknown_drugs=unknown_drugs,
            unknown_conditions=unknown_conditions,
        )


def test_schema_errors_have_unified_422_shape():
    payloads = [
        {"drugs": ["Metformin"], "egfr": 60, "alt": None},
        {"conditions": [], "drugs": ["Metformin"], "egfr": "22", "alt": None},
        {"conditions": [], "drugs": ["Metformin"], "egfr": True, "alt": None},
        {"conditions": [], "drugs": ["Metformin"], "egfr": -1, "alt": None},
    ]
    for payload in payloads:
        response = evaluate(payload)
        assert_unprocessable(response)
        assert response.json()["detail"]["errors"]

    nan_response = client.post(
        "/api/evaluate",
        content='{"conditions":[],"drugs":["Metformin"],"egfr":NaN,"alt":null}',
        headers={"Content-Type": "application/json"},
    )
    assert_unprocessable(nan_response)
    assert nan_response.json()["detail"]["errors"]


def test_duplicate_ids_are_deduplicated():
    response = evaluate({
        "conditions": ["T2DM", "T2DM"],
        "drugs": ["Metformin", "Metformin"],
        "egfr": 90,
        "alt": 25,
    })
    assert response.status_code == 200


def test_sparql_namespace_and_ask():
    select = client.post(
        "/api/sparql",
        json={"query": "SELECT ?d WHERE { ?d a :Biguanide }"},
    )
    assert select.status_code == 200
    assert select.json() == {"vars": ["d"], "rows": [{"d": "Metformin"}]}

    subclass = client.post(
        "/api/sparql",
        json={
            "query": (
                "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> "
                "SELECT ?d WHERE { ?d a/rdfs:subClassOf* :NSAID }"
            )
        },
    )
    assert subclass.status_code == 200
    assert {row["d"] for row in subclass.json()["rows"]} == {
        "Celecoxib",
        "Ibuprofen",
        "Ketoprofen",
        "Meloxicam",
        "Naproxen",
    }

    ask = client.post("/api/sparql", json={"query": "ASK { }"})
    assert ask.status_code == 200
    assert ask.json() == {"boolean": True}


def test_sparql_rejects_non_read_queries():
    for query in [
        "INSERT DATA { <urn:test> <urn:value> \"x\" }",
        "DELETE WHERE { ?s ?p ?o }",
        "CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }",
        "SELECT WHERE {",
    ]:
        response = client.post("/api/sparql", json={"query": query})
        assert response.status_code == 400


def test_lifespan_with_test_client():
    with TestClient(app) as test_client:
        assert test_client.get("/api/catalog").status_code == 200
