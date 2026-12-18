"""Contract and regression tests for the CDSS API.

Role C owns this file and the test-case format. The tests are intentionally
independent from the rule implementation: expectations come from
``tests/cases.json`` (labels cited from guidelines), never from ``app/rules.py``.

Run with:
    pytest -q

The API tests are skipped with a clear message until Role B delivers
``app/main.py``. Static UI tests and test-case integrity tests always run.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
CASES_PATH = ROOT / "tests" / "cases.json"
SCHEMA_PATH = ROOT / "tests" / "schema.json"
STATIC_DIR = ROOT / "app" / "static"

CASES: list[dict[str, Any]] = json.loads(CASES_PATH.read_text(encoding="utf-8"))
SCHEMA: dict[str, Any] = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

VALID_STATUS = {"UNSAFE", "CAUTION", "SAFE"}
VALID_SEVERITY = {"CONTRAINDICATED", "WARNING", "INFO"}
VALID_VERDICT = {"SAFE", "SAFE_WITH_NOTE", "REJECTED"}
RULE_RE = re.compile(r"^R[1-9]$")
ALL_RULES = {f"R{i}" for i in range(1, 10)}
CATEGORIES = {"positive", "negative", "boundary", "multi_rule", "missing_data", "hierarchy"}


def _load_app() -> Any | None:
    """Import the backend lazily so the UI/test-format tests still run."""
    try:
        from app.main import app  # type: ignore import-not-found
    except ModuleNotFoundError as exc:
        if exc.name in {"app", "app.main"}:
            return None
        raise
    return app


APP = _load_app()


@pytest.fixture(scope="session")
def client() -> Any:
    if APP is None:
        pytest.skip("app.main belum tersedia; API tests menunggu serah terima Role B.")
    try:
        from fastapi.testclient import TestClient
    except ModuleNotFoundError as exc:
        pytest.skip(f"TestClient tidak tersedia ({exc.name}); pasang requirements-dev.txt.")
    with TestClient(APP) as test_client:
        yield test_client


def evaluate(client: Any, payload: dict[str, Any]) -> Any:
    return client.post("/api/evaluate", json=payload)


def fired_rules(body: dict[str, Any]) -> set[str]:
    alerts = body.get("alerts") or []
    return {alert.get("rule") for alert in alerts if isinstance(alert, dict)}


def rule_ids_from_catalog(body: Any) -> set[str]:
    raw = body.get("rules") if isinstance(body, dict) else body
    if not isinstance(raw, list):
        return set()
    ids: set[str] = set()
    for item in raw:
        if isinstance(item, dict):
            value = item.get("id") or item.get("rule") or item.get("name")
            if isinstance(value, str):
                ids.add(value)
        elif isinstance(item, str):
            ids.add(item)
    return ids


# ---------------------------------------------------------------------------
# Test-case format and static UI (run even before the backend exists)
# ---------------------------------------------------------------------------


def test_cases_match_schema() -> None:
    try:
        import jsonschema
    except ModuleNotFoundError:
        pytest.skip("jsonschema belum terpasang; jalankan pip install -r requirements-dev.txt")
    jsonschema.Draft202012Validator.check_schema(SCHEMA)
    jsonschema.validate(instance=CASES, schema=SCHEMA)


def test_cases_are_structurally_valid_without_jsonschema() -> None:
    assert len(CASES) >= 25, "Target sekitar 30 kasus; minimal 25 untuk evaluasi yang bermakna."
    ids = [case["id"] for case in CASES]
    assert len(ids) == len(set(ids)), "ID test case harus unik."
    for case in CASES:
        assert re.fullmatch(r"TC-[0-9]{2}", case["id"]), case["id"]
        assert case["category"] in CATEGORIES
        assert case["expected"]["status"] in VALID_STATUS
        assert set(case["expected"]["rules"]) <= ALL_RULES
        assert set(case["expected"]["must_not_fire"]) <= ALL_RULES
        assert not (set(case["expected"]["rules"]) & set(case["expected"]["must_not_fire"]))
        assert case["input"]["drugs"], f"{case['id']}: daftar obat kosong bukan kasus evaluasi (API 422)."
        assert case["input"]["egfr"] is None or case["input"]["egfr"] >= 0
        assert case["input"]["alt"] is None or case["input"]["alt"] >= 0
        assert len(case["label_source"].strip()) >= 20


def test_all_categories_and_rules_are_covered() -> None:
    assert {case["category"] for case in CASES} == CATEGORIES
    covered = {rule for case in CASES for rule in case["expected"]["rules"]}
    assert covered == ALL_RULES, f"Aturan belum tercakup: {sorted(covered)}"


def test_r9_has_three_to_four_cases() -> None:
    r9_cases = [case["id"] for case in CASES if "R9" in case["expected"]["rules"]]
    assert 3 <= len(r9_cases) <= 4, f"R9 harus punya 3-4 kasus, ditemukan {r9_cases}"


def test_demo_patients_01_to_04_map_to_cases() -> None:
    mapped = {
        case["demo_patient"]: case["id"]
        for case in CASES
        if "demo_patient" in case
    }
    assert set(mapped) == {"P01", "P02", "P03", "P04"}, f"Pasien demo tidak lengkap: {mapped}"
    assert len(mapped) == 4


def test_static_ui_files_exist() -> None:
    for name in ("index.html", "styles.css", "app.js", "fixtures.js"):
        path = STATIC_DIR / name
        assert path.is_file(), f"File frontend hilang: {path}"
        assert path.stat().st_size > 0


def test_static_ui_is_self_contained_and_responsive() -> None:
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    assert 'name="viewport"' in html
    assert 'lang="id"' in html
    assert "styles.css" in html and "app.js" in html
    assert 'id="rxForm"' in html
    assert 'id="result"' in html
    assert 'id="demoPatientList"' in html
    assert "knowledge" in html.lower()
    fixtures = (STATIC_DIR / "fixtures.js").read_text(encoding="utf-8")
    assert "demoPatients" in fixtures
    # No CDN/external runtime dependency: the demo must work offline.
    external = re.findall(r'(?:src|href)="(https?://[^"]+)"', html)
    assert not external, f"Frontend tidak boleh bergantung pada aset eksternal: {external}"


# ---------------------------------------------------------------------------
# API contract
# ---------------------------------------------------------------------------


def test_evaluate_response_contract(client: Any) -> None:
    case = CASES[0]
    response = evaluate(client, case["input"])
    assert response.status_code == 200, response.text
    body = response.json()

    assert {"status", "alerts", "alternatives", "missing_data"} <= set(body)
    assert body["status"] in VALID_STATUS
    assert isinstance(body["alerts"], list)
    assert isinstance(body["alternatives"], list)
    assert isinstance(body["missing_data"], list)

    for alert in body["alerts"]:
        assert set(alert) >= {"rule", "severity", "drugs", "title", "rationale", "source"}
        assert RULE_RE.fullmatch(alert["rule"]), alert
        assert alert["severity"] in VALID_SEVERITY
        assert isinstance(alert["drugs"], list)
        assert isinstance(alert["title"], str) and alert["title"]
        assert isinstance(alert["rationale"], str)
        assert isinstance(alert["source"], str)

    for group in body["alternatives"]:
        assert set(group) >= {"replaces", "candidates"}
        assert group["replaces"] in case["input"]["drugs"]
        assert isinstance(group["candidates"], list)
        for candidate in group["candidates"]:
            assert set(candidate) >= {"drug", "verdict", "notes"}
            assert isinstance(candidate["drug"], str) and candidate["drug"]
            assert candidate["verdict"] in VALID_VERDICT
            assert isinstance(candidate["notes"], list)


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_case_matches_expected_label(client: Any, case: dict[str, Any]) -> None:
    response = evaluate(client, case["input"])
    assert response.status_code == 200, f"{case['id']}: {response.text}"
    body = response.json()

    assert body["status"] == case["expected"]["status"], (
        f"{case['id']} status salah: API={body['status']} label={case['expected']['status']}; "
        f"alerts={body['alerts']}"
    )

    fired = fired_rules(body)
    missing = set(case["expected"]["rules"]) - fired
    assert not missing, f"{case['id']}: aturan wajib tidak muncul {sorted(missing)}; fired={sorted(fired)}"
    unwanted = set(case["expected"]["must_not_fire"]) & fired
    assert not unwanted, f"{case['id']}: aturan terlarang muncul {sorted(unwanted)}"


def test_safe_case_has_no_alerts_and_no_missing_data(client: Any) -> None:
    case = next(item for item in CASES if item["id"] == "TC-09")
    body = evaluate(client, case["input"]).json()
    assert body["status"] == "SAFE"
    assert body["alerts"] == []
    assert body["missing_data"] == []


def test_info_only_r8_keeps_safe_status(client: Any) -> None:
    case = next(item for item in CASES if item["id"] == "TC-19")
    body = evaluate(client, case["input"]).json()
    assert body["status"] == "SAFE", "Alert INFO saja tidak boleh menaikkan status ke CAUTION."
    assert [alert["rule"] for alert in body["alerts"]] == ["R8"]
    assert body["alerts"][0]["severity"] == "INFO"


def test_null_egfr_is_not_coerced_to_zero(client: Any) -> None:
    payload = {"conditions": ["T2DM"], "drugs": ["Metformin"], "egfr": None, "alt": None}
    response = evaluate(client, payload)
    assert response.status_code == 200, response.text
    body = response.json()
    fired = fired_rules(body)
    assert "R1" not in fired and "R2" not in fired and "R9" not in fired, (
        "null tidak boleh diperlakukan sebagai 0/true."
    )
    assert body["status"] == "SAFE", "Data hilang saja tidak mengubah status menjadi CAUTION/UNSAFE."
    assert "egfr" in body["missing_data"] and "alt" in body["missing_data"], (
        "eGFR dan ALT null harus dilaporkan pada missing_data."
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"conditions": ["T2DM"], "drugs": [], "egfr": 60, "alt": None},
        {"conditions": ["T2DM"], "drugs": ["ObatTidakAda"], "egfr": 60, "alt": None},
        {"conditions": ["KondisiTidakAda"], "drugs": ["Metformin"], "egfr": 60, "alt": None},
        {"drugs": ["Metformin"], "egfr": 60, "alt": None},
        {"conditions": ["T2DM"], "drugs": ["Metformin"], "egfr": "tinggi", "alt": None},
    ],
)
def test_invalid_input_returns_422(client: Any, payload: dict[str, Any]) -> None:
    response = evaluate(client, payload)
    assert response.status_code == 422, f"harus 422, dapat {response.status_code}: {response.text}"


def test_catalog_endpoint(client: Any) -> None:
    response = client.get("/api/catalog")
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, (dict, list))
    assert json.dumps(body).strip() not in {"{}", "[]"}, "Katalog tidak boleh kosong."


def test_rules_endpoint_exposes_all_nine_rules(client: Any) -> None:
    response = client.get("/api/rules")
    assert response.status_code == 200
    ids = rule_ids_from_catalog(response.json())
    assert ALL_RULES <= ids, f"Aturan hilang: {sorted(ALL_RULES - ids)}"


def test_sparql_endpoint_is_read_only(client: Any) -> None:
    select = (
        "PREFIX : <http://www.semanticweb.org/cdss/ontology#>\n"
        "SELECT ?s ?p ?o WHERE { ?s ?p ?o } LIMIT 5"
    )
    response = client.post("/api/sparql", json={"query": select})
    assert response.status_code == 200, response.text

    update = "PREFIX : <http://www.semanticweb.org/cdss/ontology#>\nDELETE WHERE { ?s ?p ?o }"
    rejected = client.post("/api/sparql", json={"query": update})
    assert 400 <= rejected.status_code < 500, "Endpoint SPARQL harus menolak UPDATE (read-only)."


def test_ui_is_served(client: Any) -> None:
    response = client.get("/")
    if response.status_code == 404:
        response = client.get("/static/index.html")
    assert response.status_code == 200, "UI harus disajikan oleh backend."
    assert "text/html" in response.headers.get("content-type", "")
    assert "CDSS" in response.text
