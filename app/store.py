import logging
from pathlib import Path
from threading import Lock
from typing import Any

from rdflib import Graph, Namespace, RDF, RDFS, URIRef
from rdflib.namespace import OWL


logger = logging.getLogger(__name__)
ONTOLOGY_NAMESPACE = "http://www.semanticweb.org/cdss/ontology#"
ONTOLOGY_PATH = Path(__file__).resolve().parent.parent / "ontology" / "cdss.ttl"


class OntologyStore:
    def __init__(
        self,
        graph: Graph,
        namespace: str,
        base_graph: Graph | None = None,
    ) -> None:
        self.graph = graph
        self.base_graph = base_graph if base_graph is not None else graph
        self.namespace = Namespace(namespace)
        self.graph.namespace_manager.bind("", self.namespace, replace=True)
        self._catalog_cache: dict[str, Any] | None = None
        self._rules_cache: list[dict[str, str]] | None = None

    @classmethod
    def load(cls) -> "OntologyStore":
        if not ONTOLOGY_PATH.exists():
            raise RuntimeError(f"Ontology file not found: {ONTOLOGY_PATH}")

        graph = Graph()
        try:
            graph.parse(str(ONTOLOGY_PATH), format="turtle")
        except Exception as exc:
            raise RuntimeError(f"Could not parse ontology {ONTOLOGY_PATH}: {exc}") from exc

        namespace = cls._detect_namespace(graph)
        inferred_graph = cls._close_types(graph)
        return cls(inferred_graph, namespace, graph)

    @staticmethod
    def _close_types(graph: Graph) -> Graph:
        inferred = Graph()
        for triple in graph:
            inferred.add(triple)

        for subject, _, type_iri in graph.triples((None, RDF.type, None)):
            seen: set[URIRef] = set()
            pending = [type_iri]
            while pending:
                current = pending.pop()
                if current in seen:
                    continue
                seen.add(current)
                inferred.add((subject, RDF.type, current))
                pending.extend(graph.objects(current, RDFS.subClassOf))

        for prefix, uri in graph.namespaces():
            inferred.namespace_manager.bind(prefix, uri, replace=True)
        return inferred

    @staticmethod
    def _detect_namespace(graph: Graph) -> str:
        for prefix, uri in graph.namespaces():
            if prefix == "":
                return str(uri)

        ontology_iris = list(graph.subjects(RDF.type, OWL.Ontology))
        if ontology_iris:
            namespace = str(ontology_iris[0])
            if not namespace.endswith(("#", "/")):
                namespace += "#"
            return namespace

        return ONTOLOGY_NAMESPACE

    def get_catalog(self) -> dict[str, list[dict[str, str]]]:
        if self._catalog_cache is None:
            self._catalog_cache = {
                "drugs": self._get_drugs(),
                "conditions": self._get_conditions(),
            }
        return self._catalog_cache

    def get_rules(self) -> list[dict[str, str]]:
        if self._rules_cache is None:
            query = """
                SELECT ?rule ?rule_id ?title ?severity_label ?rationale ?source ?swrl
                WHERE {
                    ?rule a :ClinicalRule ;
                          :ruleId ?rule_id ;
                          rdfs:label ?title ;
                          :hasSeverity ?severity ;
                          :rationale ?rationale ;
                          :source ?source .
                    ?severity rdfs:label ?severity_label .
                    OPTIONAL { ?rule :swrl ?swrl . }
                }
            """
            rows = self.base_graph.query(query, initNs={"": str(self.namespace), "rdfs": str(RDFS)})
            rules = []
            for row in rows:
                rules.append({
                    "id": str(row.rule_id),
                    "title": str(row.title),
                    "severity": str(row.severity_label),
                    "description": str(row.rationale),
                    "source": str(row.source),
                    "swrl": str(row.swrl) if row.swrl is not None else "",
                })
            rules.sort(key=lambda item: int(item["id"][1:]))
            self._rules_cache = rules
        return self._rules_cache

    def create_work_graph(self) -> Graph:
        graph = Graph()
        for triple in self.graph:
            graph.add(triple)
        for prefix, uri in self.graph.namespaces():
            graph.namespace_manager.bind(prefix, uri, replace=True)
        return graph

    def _get_drugs(self) -> list[dict[str, str]]:
        query = """
            SELECT ?drug ?label ?group_label
            WHERE {
                ?drug rdf:type/rdfs:subClassOf* :Drug ;
                      rdfs:label ?label ;
                      :inGroup ?group .
                ?group rdfs:label ?group_label .
            }
        """
        rows = self.base_graph.query(
            query,
            initNs={"": str(self.namespace), "rdf": str(RDF), "rdfs": str(RDFS)},
        )
        drugs = [
            {"id": shorten(row.drug, self.namespace), "label": str(row.label), "group": str(row.group_label)}
            for row in rows
        ]
        return sorted(drugs, key=lambda item: item["id"])

    def _get_conditions(self) -> list[dict[str, str]]:
        query = """
            SELECT ?condition ?label ?group_label
            WHERE {
                ?condition rdf:type/rdfs:subClassOf* :DiseaseCondition ;
                           rdfs:label ?label .
                ?condition rdf:type ?type .
                ?type rdfs:subClassOf* ?group .
                ?group rdfs:subClassOf :DiseaseCondition ;
                       rdfs:label ?group_label .
            }
        """
        rows = self.base_graph.query(
            query,
            initNs={"": str(self.namespace), "rdf": str(RDF), "rdfs": str(RDFS)},
        )
        conditions = [
            {
                "id": shorten(row.condition, self.namespace),
                "label": str(row.label),
                "group": str(row.group_label),
            }
            for row in rows
        ]
        return sorted(conditions, key=lambda item: item["id"])


_store: OntologyStore | None = None
_store_lock = Lock()


def get_store() -> OntologyStore:
    global _store
    if _store is None:
        with _store_lock:
            if _store is None:
                _store = OntologyStore.load()
    return _store


def get_catalog() -> dict[str, list[dict[str, str]]]:
    return get_store().get_catalog()


def get_rules() -> list[dict[str, str]]:
    return get_store().get_rules()


def shorten(term: Any, namespace: Namespace | str | None = None) -> str:
    if namespace is None:
        namespace = get_store().namespace
    text = str(term)
    namespace_text = str(namespace)
    if isinstance(term, URIRef) and text.startswith(namespace_text):
        return text[len(namespace_text):]
    return text
