from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def evaluate(payload):
    return client.post("/api/evaluate", json=payload)


def test_root_contains_cdss():
    response = client.get("/")
    assert response.status_code == 200
    assert "CDSS" in response.text


def test_catalog_and_rules():
    catalog = client.get("/api/catalog")
    assert catalog.status_code == 200
    assert len(catalog.json()["drugs"]) >= 20
    assert len(catalog.json()["conditions"]) == 7

    rules = client.get("/api/rules")
    assert rules.status_code == 200
    assert [rule["id"] for rule in rules.json()] == [f"R{i}" for i in range(1, 9)]


def test_safe_scenario():
    response = evaluate({"conditions": ["T2DM"], "drugs": ["Metformin"], "egfr": 60, "alt": None})
    assert response.status_code == 200
    assert response.headers["X-CDSS-Dummy"] == "true"
    assert response.json()["status"] == "SAFE"


def test_unmatched_scenario_has_unmatched_header():
    response = evaluate({"conditions": ["Hypertension"], "drugs": ["Losartan"], "egfr": 80, "alt": None})
    assert response.status_code == 200
    assert response.headers["X-CDSS-Dummy-Match"] == "unmatched"
    assert response.json() == {
        "status": "SAFE",
        "alerts": [],
        "alternatives": [],
        "missing_data": [],
    }


def test_missing_data_scenario():
    response = evaluate({"conditions": ["CKD", "T2DM"], "drugs": ["Metformin"], "egfr": None, "alt": None})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "SAFE"
    assert body["missing_data"] == ["egfr"]


def test_r1_scenario_and_alert_order():
    response = evaluate({"conditions": ["CKD", "T2DM"], "drugs": ["Metformin"], "egfr": 22, "alt": None})
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "UNSAFE"
    assert body["alerts"][0]["rule"] == "R1"


def test_r2_and_sitagliptin_scenarios():
    r2 = evaluate({"conditions": ["CKD", "T2DM"], "drugs": ["Metformin"], "egfr": 30, "alt": None})
    assert r2.status_code == 200
    assert r2.json()["alerts"][0]["rule"] == "R2"

    r8 = evaluate({"conditions": ["T2DM"], "drugs": ["Sitagliptin"], "egfr": 40, "alt": None})
    assert r8.status_code == 200
    assert r8.json()["alerts"][0]["rule"] == "R8"


def test_r4_r5_scenario_and_remaining_alerts():
    response = evaluate({
        "conditions": ["CKD"],
        "drugs": ["Atenolol", "Ibuprofen", "Hydrochlorothiazide"],
        "egfr": 35,
        "alt": None,
    })
    body = response.json()
    assert [alert["rule"] for alert in body["alerts"]] == ["R5", "R4"]
    assert body["alternatives"][0]["remaining_alerts"] == [{"rule": "R4", "drugs": ["Atenolol"]}]


def test_empty_drugs_422():
    response = evaluate({"conditions": [], "drugs": [], "egfr": 60, "alt": None})
    assert response.status_code == 422
    assert response.json()["detail"]["message"]


def test_unknown_drug_422():
    response = evaluate({"conditions": [], "drugs": ["UnknownDrug"], "egfr": 60, "alt": None})
    assert response.status_code == 422
    assert response.json()["detail"]["unknown_drugs"] == ["UnknownDrug"]


def test_unknown_condition_422():
    response = evaluate({"conditions": ["UnknownCondition"], "drugs": ["Metformin"], "egfr": 60, "alt": None})
    assert response.status_code == 422
    assert response.json()["detail"]["unknown_conditions"] == ["UnknownCondition"]


def test_conditions_missing_422():
    response = evaluate({"drugs": ["Metformin"], "egfr": 60, "alt": None})
    assert response.status_code == 422


def test_negative_and_non_numeric_labs():
    negative = evaluate({"conditions": [], "drugs": ["Metformin"], "egfr": -1, "alt": None})
    assert negative.status_code == 422

    text = evaluate({"conditions": [], "drugs": ["Metformin"], "egfr": "high", "alt": None})
    assert text.status_code == 422


def test_duplicate_ids_are_deduplicated():
    response = evaluate({
        "conditions": ["T2DM", "T2DM"],
        "drugs": ["Metformin", "Metformin"],
        "egfr": 60,
        "alt": None,
    })
    assert response.status_code == 200


def test_sparql_select_and_ask():
    select = client.post("/api/sparql", json={"query": "SELECT * WHERE { }"})
    assert select.status_code == 200
    assert "vars" in select.json()
    assert "rows" in select.json()

    ask = client.post("/api/sparql", json={"query": "ASK { }"})
    assert ask.status_code == 200
    assert ask.json() == {"boolean": True}


def test_sparql_rejects_update_and_malformed_queries():
    rejected_queries = [
        "INSERT DATA { <urn:test> <urn:value> \"x\" }",
        "DELETE WHERE { ?s ?p ?o }",
        "CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }",
        "SELECT WHERE {",
    ]
    for query in rejected_queries:
        response = client.post("/api/sparql", json={"query": query})
        assert response.status_code == 400


def test_every_dummy_alternative_is_in_catalog():
    catalog = client.get("/api/catalog").json()
    drug_ids = {drug["id"] for drug in catalog["drugs"]}
    candidate_ids = {
        "Linagliptin", "Sitagliptin", "InsulinGlargine",
        "Paracetamol", "Celecoxib", "Amlodipine",
    }
    assert candidate_ids <= drug_ids
