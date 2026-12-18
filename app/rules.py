from threading import Lock
from typing import Any

from rdflib import Graph, Namespace, RDF, RDFS, URIRef
from rdflib.plugins.sparql import prepareUpdate

from app.store import OntologyStore, shorten


IMPLEMENTED_RULE_IDS = {f"R{i}" for i in range(1, 10)}
HAS_ALERT = URIRef("http://www.semanticweb.org/cdss/ontology#hasAlert")
HAS_DRUG = URIRef("http://www.semanticweb.org/cdss/ontology#hasDrug")
UNSAFE = URIRef("http://www.semanticweb.org/cdss/ontology#UnsafePrescription")
CAUTION = URIRef("http://www.semanticweb.org/cdss/ontology#CautionPrescription")

_rule_updates: dict[str, list[Any]] = {}
_rule_updates_lock = Lock()
_rule_ids_validated = False
_rule_ids_lock = Lock()


RULE_UPDATE_TEMPLATES = [
    """
    INSERT {
      ?alert a :Alert ; :triggeredBy ?rule ; :involvesDrug ?d .
      ?rx :hasAlert ?alert .
    } WHERE {
      ?rx a :Prescription ; :forPatient ?p ; :hasDrug ?d .
      ?d a :Biguanide .
      ?p :hasEGFR ?e .
      ?rule a :ClinicalRule ; :ruleId "R1" .
      FILTER(?e < 30)
      BIND(IRI(CONCAT(STR(?rx), "/", "R1")) AS ?alert)
    }
    """,
    """
    INSERT {
      ?alert a :Alert ; :triggeredBy ?rule ; :involvesDrug ?d .
      ?rx :hasAlert ?alert .
    } WHERE {
      ?rx a :Prescription ; :forPatient ?p ; :hasDrug ?d .
      ?d a :Biguanide .
      ?p :hasEGFR ?e .
      ?rule a :ClinicalRule ; :ruleId "R2" .
      FILTER(?e >= 30 && ?e < 45)
      BIND(IRI(CONCAT(STR(?rx), "/", "R2")) AS ?alert)
    }
    """,
    """
    INSERT {
      ?alert a :Alert ; :triggeredBy ?rule ; :involvesDrug ?d .
      ?rx :hasAlert ?alert .
    } WHERE {
      ?rx a :Prescription ; :forPatient ?p ; :hasDrug ?d .
      ?d a :NSAID .
      ?p :hasCondition ?c .
      ?c a :PepticUlcerDisease .
      ?rule a :ClinicalRule ; :ruleId "R3" .
      BIND(IRI(CONCAT(STR(?rx), "/", "R3")) AS ?alert)
    }
    """,
    """
    INSERT {
      ?alert a :Alert ; :triggeredBy ?rule ; :involvesDrug ?d .
      ?rx :hasAlert ?alert .
    } WHERE {
      ?rx a :Prescription ; :forPatient ?p ; :hasDrug ?d .
      ?d a :NSAID .
      ?rule a :ClinicalRule ; :ruleId "R4" .
      {
        ?p :hasCondition ?c .
        ?c a :ChronicKidneyDisease .
      } UNION {
        ?p :hasEGFR ?e .
        FILTER(?e < 30)
      }
      BIND(IRI(CONCAT(STR(?rx), "/", "R4")) AS ?alert)
    }
    """,
    """
    INSERT {
      ?alert a :Alert ; :triggeredBy ?rule ; :involvesDrug ?a, ?b, ?c .
      ?rx :hasAlert ?alert .
    } WHERE {
      ?rx a :Prescription ; :hasDrug ?a, ?b, ?c .
      ?a a :RAASInhibitor .
      ?b a :Diuretic .
      ?c a :NSAID .
      ?rule a :ClinicalRule ; :ruleId "R5" .
      BIND(IRI(CONCAT(STR(?rx), "/", "R5")) AS ?alert)
    }
    """,
    """
    INSERT {
      ?alert a :Alert ; :triggeredBy ?rule ; :involvesDrug ?a, ?c .
      ?rx :hasAlert ?alert .
    } WHERE {
      ?rx a :Prescription ; :hasDrug ?a, ?c .
      ?a a :RAASInhibitor .
      ?c a :NSAID .
      ?rule a :ClinicalRule ; :ruleId "R6" .
      FILTER NOT EXISTS {
        ?rx :hasDrug ?d .
        ?d a :Diuretic .
      }
      BIND(IRI(CONCAT(STR(?rx), "/", "R6")) AS ?alert)
    }
    """,
    """
    INSERT {
      ?alert a :Alert ; :triggeredBy ?rule ; :involvesDrug ?d .
      ?rx :hasAlert ?alert .
    } WHERE {
      ?rx a :Prescription ; :forPatient ?p ; :hasDrug ?d .
      ?d a :NonNSAIDAnalgesic .
      ?rule a :ClinicalRule ; :ruleId "R7" .
      {
        ?p :hasCondition ?c .
        ?c a :LiverDisease .
      } UNION {
        ?p :hasALT ?a .
        FILTER(?a > 120)
      }
      BIND(IRI(CONCAT(STR(?rx), "/", "R7")) AS ?alert)
    }
    """,
    """
    INSERT {
      ?alert a :Alert ; :triggeredBy ?rule ; :involvesDrug ?d .
      ?rx :hasAlert ?alert .
    } WHERE {
      ?rx a :Prescription ; :forPatient ?p ; :hasDrug ?d .
      ?d a :DPP4Inhibitor .
      FILTER(?d = :Sitagliptin)
      ?p :hasEGFR ?e .
      ?rule a :ClinicalRule ; :ruleId "R8" .
      FILTER(?e < 45)
      BIND(IRI(CONCAT(STR(?rx), "/", "R8")) AS ?alert)
    }
    """,
    """
    INSERT {
      ?alert a :Alert ; :triggeredBy ?rule ; :involvesDrug ?d .
      ?rx :hasAlert ?alert .
    } WHERE {
      ?rx a :Prescription ; :forPatient ?p ; :hasDrug ?d .
      ?d a :Biguanide .
      ?rule a :ClinicalRule ; :ruleId "R9" .
      {
        ?p :hasCondition ?c .
        ?c a :LiverDisease .
      } UNION {
        ?p :hasALT ?a .
        FILTER(?a > 120)
      }
      BIND(IRI(CONCAT(STR(?rx), "/", "R9")) AS ?alert)
    }
    """,
]

CLASSIFY_UPDATES = [
    """
    INSERT { ?rx a :UnsafePrescription }
    WHERE {
      ?rx :hasAlert ?alert .
      ?alert :triggeredBy ?rule .
      ?rule :hasSeverity ?severity .
      ?severity :rank 3 .
    }
    """,
    """
    INSERT { ?rx a :CautionPrescription }
    WHERE {
      ?rx :hasAlert ?alert .
      ?alert :triggeredBy ?rule .
      ?rule :hasSeverity ?severity .
      ?severity :rank 2 .
      FILTER NOT EXISTS {
        ?rx :hasAlert ?unsafe_alert .
        ?unsafe_alert :triggeredBy ?unsafe_rule .
        ?unsafe_rule :hasSeverity ?unsafe_severity .
        ?unsafe_severity :rank 3 .
      }
    }
    """,
]


def _init_ns(namespace: Namespace) -> dict[str, str]:
    return {
        "": str(namespace),
        "rdf": str(RDF),
        "rdfs": str(RDFS),
    }


def get_rule_updates(namespace: Namespace) -> list[Any]:
    key = str(namespace)
    if key not in _rule_updates:
        with _rule_updates_lock:
            if key not in _rule_updates:
                init_ns = _init_ns(namespace)
                updates = [
                    prepareUpdate(template, initNs=init_ns)
                    for template in RULE_UPDATE_TEMPLATES + CLASSIFY_UPDATES
                ]
                _rule_updates[key] = updates
    return _rule_updates[key]


def ensure_rule_ids(store: OntologyStore) -> None:
    global _rule_ids_validated
    if _rule_ids_validated:
        return
    with _rule_ids_lock:
        if _rule_ids_validated:
            return
        rows = store.graph.query(
            "SELECT ?id WHERE { ?rule a :ClinicalRule ; :ruleId ?id }",
            initNs=_init_ns(store.namespace),
        )
        rule_ids = {str(row.id) for row in rows}
        if rule_ids != IMPLEMENTED_RULE_IDS:
            missing = sorted(IMPLEMENTED_RULE_IDS - rule_ids)
            extra = sorted(rule_ids - IMPLEMENTED_RULE_IDS)
            raise RuntimeError(
                "Ontology rule IDs do not match implemented rules "
                f"(missing={missing}, extra={extra})"
            )
        _rule_ids_validated = True


def _reset_evaluation(graph: Graph, rx: URIRef) -> None:
    alerts = list(graph.objects(rx, HAS_ALERT))
    graph.remove((rx, HAS_ALERT, None))
    graph.remove((rx, HAS_DRUG, None))
    graph.remove((rx, RDF.type, UNSAFE))
    graph.remove((rx, RDF.type, CAUTION))
    for alert in alerts:
        graph.remove((alert, None, None))


def apply_rules(
    graph: Graph,
    rx: URIRef,
    drugs: list[str],
    namespace: Namespace,
) -> None:
    _reset_evaluation(graph, rx)
    for drug_id in drugs:
        graph.add((rx, HAS_DRUG, namespace[drug_id]))

    updates = get_rule_updates(namespace)
    init_ns = _init_ns(namespace)
    for update in updates:
        graph.update(update, initNs=init_ns)


def collect_alerts(
    graph: Graph,
    rx: URIRef,
    drugs: list[str],
    namespace: Namespace,
) -> list[dict[str, Any]]:
    query = """
        SELECT ?rule_id ?rank ?severity ?title ?rationale ?source ?drug
        WHERE {
            ?rx :hasAlert ?alert .
            ?alert :triggeredBy ?rule ; :involvesDrug ?drug .
            ?rule :ruleId ?rule_id ; rdfs:label ?title ;
                  :rationale ?rationale ; :source ?source ;
                  :hasSeverity ?severity_node .
            ?severity_node rdfs:label ?severity ; :rank ?rank .
        }
    """
    rows = graph.query(
        query,
        initBindings={"rx": rx},
        initNs=_init_ns(namespace),
    )
    grouped: dict[str, dict[str, Any]] = {}
    for row in rows:
        rule_id = str(row.rule_id)
        entry = grouped.setdefault(rule_id, {
            "rule": rule_id,
            "rank": int(row.rank),
            "severity": str(row.severity),
            "title": str(row.title),
            "rationale": str(row.rationale),
            "source": str(row.source),
            "involved": set(),
        })
        entry["involved"].add(shorten(row.drug, namespace))

    request_order = {drug_id: index for index, drug_id in enumerate(drugs)}
    alerts = []
    for entry in grouped.values():
        entry["drugs"] = sorted(
            entry["involved"],
            key=lambda drug_id: request_order.get(drug_id, len(request_order)),
        )
        del entry["involved"]
        alerts.append(entry)

    alerts.sort(key=lambda alert: (-alert["rank"], int(alert["rule"][1:])))
    return alerts
