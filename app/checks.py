from rdflib import Graph, Namespace, RDF, URIRef


def _has_type(graph: Graph, subject: URIRef, type_iri: URIRef) -> bool:
    return (subject, RDF.type, type_iri) in graph


def _has_typed_condition(
    graph: Graph,
    patient: URIRef,
    namespace: Namespace,
    condition_type: URIRef,
) -> bool:
    for _, _, condition in graph.triples((patient, namespace.hasCondition, None)):
        if _has_type(graph, condition, condition_type):
            return True
    return False


def get_missing_data(
    graph: Graph,
    patient: URIRef,
    rx: URIRef,
    namespace: Namespace,
    egfr: float | None,
    alt: float | None,
) -> list[str]:
    drugs = list(graph.objects(rx, namespace.hasDrug))
    missing: list[str] = []

    has_biguanide = any(_has_type(graph, drug, namespace.Biguanide) for drug in drugs)
    has_nsaid = any(_has_type(graph, drug, namespace.NSAID) for drug in drugs)
    has_sitagliptin = namespace.Sitagliptin in drugs
    has_non_nsaid_analgesic = any(
        _has_type(graph, drug, namespace.NonNSAIDAnalgesic)
        for drug in drugs
    )
    has_ckd = _has_typed_condition(
        graph,
        patient,
        namespace,
        namespace.ChronicKidneyDisease,
    )
    has_liver_disease = _has_typed_condition(
        graph,
        patient,
        namespace,
        namespace.LiverDisease,
    )

    egfr_needed = (
        has_biguanide
        or has_sitagliptin
        or (has_nsaid and not has_ckd)
    )
    alt_needed = (
        (has_non_nsaid_analgesic and not has_liver_disease)
        or (has_biguanide and not has_liver_disease)
    )

    if egfr is None and egfr_needed:
        missing.append("egfr")
    if alt is None and alt_needed:
        missing.append("alt")
    return missing
