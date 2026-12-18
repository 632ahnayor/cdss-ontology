from typing import Any

from rdflib import Graph, Namespace

from app.rules import apply_rules, collect_alerts
from app.store import shorten


VERDICT_ORDER = {"SAFE": 0, "SAFE_WITH_NOTE": 1, "REJECTED": 2}


def _candidate_ids(
    graph: Graph,
    target_id: str,
    request_drugs: list[str],
    namespace: Namespace,
) -> list[str]:
    target = namespace[target_id]
    group = graph.value(target, namespace.inGroup)
    if group is None:
        return []

    existing = set(request_drugs)
    candidates = []
    for candidate in graph.subjects(namespace.inGroup, group):
        candidate_id = shorten(candidate, namespace)
        eligible = graph.value(candidate, namespace.eligibleAsAlternative)
        if (
            candidate_id != target_id
            and candidate_id not in existing
            and eligible is not None
            and bool(eligible)
        ):
            candidates.append(candidate_id)
    return sorted(candidates)


def _remaining_alerts(
    graph: Graph,
    rx: Any,
    request_drugs: list[str],
    target_id: str,
    namespace: Namespace,
) -> list[dict[str, Any]]:
    remaining_drugs = [drug_id for drug_id in request_drugs if drug_id != target_id]
    apply_rules(graph, rx, remaining_drugs, namespace)
    alerts = collect_alerts(graph, rx, remaining_drugs, namespace)
    return [
        {"rule": alert["rule"], "drugs": alert["drugs"]}
        for alert in alerts
    ]


def _candidate_verdict(
    graph: Graph,
    rx: Any,
    request_drugs: list[str],
    target_id: str,
    candidate_id: str,
    namespace: Namespace,
) -> dict[str, Any]:
    replacement_drugs = [
        candidate_id if drug_id == target_id else drug_id
        for drug_id in request_drugs
    ]
    apply_rules(graph, rx, replacement_drugs, namespace)
    alerts = collect_alerts(graph, rx, replacement_drugs, namespace)
    involved = [
        alert
        for alert in alerts
        if candidate_id in alert["drugs"]
    ]

    if not involved:
        verdict = "SAFE"
        notes: list[str] = []
    elif all(alert["rank"] == 1 for alert in involved):
        verdict = "SAFE_WITH_NOTE"
        notes = sorted(alert["rule"] for alert in involved)
    else:
        verdict = "REJECTED"
        notes = sorted(alert["rule"] for alert in involved)

    return {
        "drug": candidate_id,
        "verdict": verdict,
        "notes": notes,
    }


def build_alternatives(
    graph: Graph,
    rx: Any,
    request_drugs: list[str],
    namespace: Namespace,
    original_alerts: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    alternatives = []
    alert_drugs = {
        drug_id
        for alert in original_alerts
        for drug_id in alert["drugs"]
    }

    for target_id in request_drugs:
        if target_id not in alert_drugs:
            continue

        remaining = _remaining_alerts(
            graph,
            rx,
            request_drugs,
            target_id,
            namespace,
        )
        candidates = []
        for candidate_id in _candidate_ids(
            graph,
            target_id,
            request_drugs,
            namespace,
        ):
            candidates.append(
                _candidate_verdict(
                    graph,
                    rx,
                    request_drugs,
                    target_id,
                    candidate_id,
                    namespace,
                )
            )

        candidates.sort(
            key=lambda item: (
                VERDICT_ORDER[item["verdict"]],
                item["drug"],
            )
        )
        if candidates:
            alternatives.append({
                "replaces": target_id,
                "candidates": candidates,
                "remaining_alerts": remaining,
            })

    return alternatives
