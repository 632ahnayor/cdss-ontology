from decimal import Decimal
from typing import Any

from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD

from app.alternatives import build_alternatives
from app.checks import get_missing_data
from app.dummy import MISSING_DATA_ONLY_STATUS
from app.rules import apply_rules, collect_alerts, ensure_rule_ids
from app.store import get_store


EVAL_NAMESPACE = Namespace("urn:cdss:eval#")


def _add_request_graph(
    graph: Graph,
    namespace: Namespace,
    patient: URIRef,
    rx: URIRef,
    conditions: list[str],
    drugs: list[str],
    egfr: float | None,
    alt: float | None,
) -> None:
    graph.add((patient, RDF.type, namespace.Patient))
    graph.add((rx, RDF.type, namespace.Prescription))
    graph.add((rx, namespace.forPatient, patient))

    for condition_id in conditions:
        graph.add((patient, namespace.hasCondition, namespace[condition_id]))
    for drug_id in drugs:
        graph.add((rx, namespace.hasDrug, namespace[drug_id]))

    if egfr is not None:
        graph.add((
            patient,
            namespace.hasEGFR,
            Literal(Decimal(str(egfr)), datatype=XSD.decimal),
        ))
    if alt is not None:
        graph.add((
            patient,
            namespace.hasALT,
            Literal(Decimal(str(alt)), datatype=XSD.decimal),
        ))


def _status(alerts: list[dict[str, Any]]) -> str:
    if any(alert["rank"] == 3 for alert in alerts):
        return "UNSAFE"
    if any(alert["rank"] == 2 for alert in alerts):
        return "CAUTION"
    return "SAFE"


def _api_alert(alert: dict[str, Any]) -> dict[str, Any]:
    return {
        "rule": alert["rule"],
        "severity": alert["severity"],
        "drugs": alert["drugs"],
        "title": alert["title"],
        "rationale": alert["rationale"],
        "source": alert["source"],
    }


def evaluate(
    conditions: list[str],
    drugs: list[str],
    egfr: float | None,
    alt: float | None,
) -> dict[str, Any]:
    store = get_store()
    ensure_rule_ids(store)
    namespace = store.namespace

    patient = EVAL_NAMESPACE.patient
    rx = EVAL_NAMESPACE.prescription
    graph = store.create_work_graph()
    _add_request_graph(
        graph,
        namespace,
        patient,
        rx,
        conditions,
        drugs,
        egfr,
        alt,
    )

    apply_rules(graph, rx, drugs, namespace)
    alerts = collect_alerts(graph, rx, drugs, namespace)
    missing_data = get_missing_data(
        graph,
        patient,
        rx,
        namespace,
        egfr,
        alt,
    )
    alternatives = build_alternatives(
        graph,
        rx,
        drugs,
        namespace,
        alerts,
    )

    status = _status(alerts)
    if status == "SAFE" and missing_data:
        status = MISSING_DATA_ONLY_STATUS

    return {
        "status": status,
        "alerts": [_api_alert(alert) for alert in alerts],
        "alternatives": alternatives,
        "missing_data": missing_data,
    }
