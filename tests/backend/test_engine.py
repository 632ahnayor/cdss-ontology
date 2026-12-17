import os

from fastapi.testclient import TestClient
from rdflib import RDF

from tests.backend.test_dummy import SCENARIOS, expected_response


os.environ.pop("CDSS_DUMMY", None)

from app.main import app
from app.engine import EVAL_NAMESPACE, _add_request_graph
from app.rules import CAUTION, UNSAFE, apply_rules
from app.store import get_store


client = TestClient(app)


def evaluate(payload):
    os.environ.pop("CDSS_DUMMY", None)
    return client.post("/api/evaluate", json=payload)


def test_all_v21_scenarios_match_dummy_reference():
    for scenario in SCENARIOS:
        response = evaluate(scenario["input"])
        assert response.status_code == 200
        assert "X-CDSS-Dummy" not in response.headers
        assert response.json() == expected_response(scenario)


def test_metformin_threshold_boundaries():
    cases = [
        (29.9, "R1"),
        (30.0, "R2"),
        (44.9, "R2"),
        (45.0, None),
    ]
    for egfr, rule_id in cases:
        response = evaluate({
            "conditions": ["T2DM"],
            "drugs": ["Metformin"],
            "egfr": egfr,
            "alt": 25,
        })
        rules = [alert["rule"] for alert in response.json()["alerts"]]
        assert rule_id in rules if rule_id else not rules


def test_alt_threshold_boundaries():
    for alt, rule_id in [(120.0, None), (120.1, "R9")]:
        response = evaluate({
            "conditions": ["T2DM"],
            "drugs": ["Metformin"],
            "egfr": 90,
            "alt": alt,
        })
        rules = [alert["rule"] for alert in response.json()["alerts"]]
        assert rule_id in rules if rule_id else not rules

    response = evaluate({
        "conditions": ["T2DM"],
        "drugs": ["Paracetamol"],
        "egfr": 90,
        "alt": 120.1,
    })
    assert [alert["rule"] for alert in response.json()["alerts"]] == ["R7"]


def test_sitagliptin_threshold_boundaries():
    for egfr, rule_id in [(44.9, "R8"), (45.0, None)]:
        response = evaluate({
            "conditions": ["T2DM"],
            "drugs": ["Sitagliptin"],
            "egfr": egfr,
            "alt": 25,
        })
        rules = [alert["rule"] for alert in response.json()["alerts"]]
        assert rule_id in rules if rule_id else not rules


def test_celecoxib_uses_nsaid_hierarchy():
    response = evaluate({
        "conditions": ["PUD", "CKD"],
        "drugs": ["Celecoxib"],
        "egfr": 42,
        "alt": 25,
    })
    assert [alert["rule"] for alert in response.json()["alerts"]] == ["R3", "R4"]


def test_null_labs_do_not_trigger_numeric_rules():
    response = evaluate({
        "conditions": ["T2DM"],
        "drugs": ["Metformin"],
        "egfr": None,
        "alt": 25,
    })
    assert response.json()["alerts"] == []
    assert response.json()["missing_data"] == ["egfr"]

    response = evaluate({
        "conditions": ["T2DM"],
        "drugs": ["Sitagliptin"],
        "egfr": None,
        "alt": 25,
    })
    assert response.json()["alerts"] == []
    assert response.json()["missing_data"] == ["egfr"]


def test_condition_routes_do_not_require_missing_lab():
    response = evaluate({
        "conditions": ["CKD"],
        "drugs": ["Ibuprofen"],
        "egfr": None,
        "alt": 25,
    })
    assert [alert["rule"] for alert in response.json()["alerts"]] == ["R4"]
    assert response.json()["missing_data"] == []

    response = evaluate({
        "conditions": ["LD"],
        "drugs": ["Metformin"],
        "egfr": 90,
        "alt": None,
    })
    assert [alert["rule"] for alert in response.json()["alerts"]] == ["R9"]
    assert response.json()["missing_data"] == []


def test_r5_and_r6_are_mutually_exclusive():
    with_diuretic = evaluate({
        "conditions": [],
        "drugs": ["Lisinopril", "Hydrochlorothiazide", "Ibuprofen"],
        "egfr": 42,
        "alt": 25,
    })
    assert [alert["rule"] for alert in with_diuretic.json()["alerts"]] == ["R5"]

    without_diuretic = evaluate({
        "conditions": [],
        "drugs": ["Lisinopril", "Ibuprofen"],
        "egfr": 42,
        "alt": 25,
    })
    assert [alert["rule"] for alert in without_diuretic.json()["alerts"]] == ["R6"]


def test_request_isolation_and_base_graph_immutability():
    store = get_store()
    triple_count = len(store.base_graph)

    first = evaluate({
        "conditions": ["T2DM"],
        "drugs": ["Metformin"],
        "egfr": 22,
        "alt": 25,
    })
    safe = evaluate({
        "conditions": ["T2DM"],
        "drugs": ["Metformin"],
        "egfr": 90,
        "alt": 25,
    })
    second = evaluate({
        "conditions": ["T2DM"],
        "drugs": ["Metformin"],
        "egfr": 22,
        "alt": 25,
    })

    assert first.json()["status"] == "UNSAFE"
    assert safe.json()["status"] == "SAFE"
    assert second.json() == first.json()
    assert len(store.base_graph) == triple_count


def test_missing_alt_and_duplicate_ids():
    response = evaluate({
        "conditions": ["T2DM"],
        "drugs": ["Metformin"],
        "egfr": 60,
        "alt": None,
    })
    assert response.json()["missing_data"] == ["alt"]

    response = evaluate({
        "conditions": ["T2DM", "T2DM"],
        "drugs": ["Metformin", "Metformin"],
        "egfr": 90,
        "alt": 25,
    })
    assert response.status_code == 200


def test_prescription_never_receives_unsafe_and_caution_types():
    store = get_store()
    graph = store.create_work_graph()
    patient = EVAL_NAMESPACE.patient
    rx = EVAL_NAMESPACE.prescription
    _add_request_graph(
        graph,
        store.namespace,
        patient,
        rx,
        ["T2DM"],
        ["Metformin"],
        22,
        25,
    )
    apply_rules(graph, rx, ["Metformin"], store.namespace)
    assert (rx, RDF.type, UNSAFE) in graph
    assert (rx, RDF.type, CAUTION) not in graph


def test_competency_and_snap_queries():
    queries = {
        "CQ1": (
            "PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> "
            "PREFIX : <http://www.semanticweb.org/cdss/ontology#> "
            "SELECT ?d WHERE { ?d rdf:type :NSAID }"
        ),
        "CQ2": (
            "PREFIX : <http://www.semanticweb.org/cdss/ontology#> "
            "SELECT ?d WHERE { :Metformin :inGroup ?g . "
            "?d :inGroup ?g . ?d :eligibleAsAlternative true . "
            "FILTER(?d != :Metformin) }"
        ),
        "CQ3": (
            "PREFIX : <http://www.semanticweb.org/cdss/ontology#> "
            "SELECT ?d WHERE { ?d :eligibleAsAlternative false }"
        ),
        "CQ4": (
            "PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> "
            "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> "
            "PREFIX : <http://www.semanticweb.org/cdss/ontology#> "
            "SELECT ?id ?label ?sev WHERE { "
            "?r rdf:type :ClinicalRule . ?r :ruleId ?id . "
            "?r rdfs:label ?label . ?r :hasSeverity ?sev } ORDER BY ?id"
        ),
        "CQ5": (
            "PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> "
            "PREFIX : <http://www.semanticweb.org/cdss/ontology#> "
            "SELECT ?id ?src WHERE { "
            "?r rdf:type :ClinicalRule . ?r :ruleId ?id . ?r :source ?src } "
            "ORDER BY ?id"
        ),
        "S1": (
            "PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> "
            "PREFIX : <http://www.semanticweb.org/cdss/ontology#> "
            "SELECT ?d WHERE { ?d rdf:type :NSAID }"
        ),
        "S2": (
            "PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> "
            "PREFIX : <http://www.semanticweb.org/cdss/ontology#> "
            "SELECT ?d WHERE { ?d rdf:type :NonNSAIDAnalgesic . "
            "?d :eligibleAsAlternative true }"
        ),
        "S3": (
            "PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> "
            "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> "
            "PREFIX : <http://www.semanticweb.org/cdss/ontology#> "
            "SELECT ?id ?label ?sev WHERE { "
            "?r rdf:type :ClinicalRule . ?r :ruleId ?id . "
            "?r rdfs:label ?label . ?r :hasSeverity ?sev } ORDER BY ?id"
        ),
    }
    results = {}
    for name, query in queries.items():
        response = client.post("/api/sparql", json={"query": query})
        assert response.status_code == 200
        results[name] = response.json()["rows"]

    nsaid = {"Celecoxib", "Ibuprofen", "Ketoprofen", "Meloxicam", "Naproxen"}
    assert {row["d"] for row in results["CQ1"]} == nsaid
    assert {row["d"] for row in results["S1"]} == nsaid
    assert {row["d"] for row in results["CQ2"]} == {
        "InsulinGlargine",
        "Linagliptin",
        "Sitagliptin",
    }
    assert {row["d"] for row in results["CQ3"]} == {
        "Atenolol",
        "Glibenclamide",
    }
    assert {row["d"] for row in results["S2"]} == {"Paracetamol"}
    for name in ("CQ4", "CQ5", "S3"):
        assert [row["id"] for row in results[name]] == [
            f"R{i}" for i in range(1, 10)
        ]
