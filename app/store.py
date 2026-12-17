import logging
from pathlib import Path

from rdflib import Graph, Namespace, RDF
from rdflib.namespace import OWL


logger = logging.getLogger(__name__)
ONTOLOGY_NAMESPACE = "http://www.semanticweb.org/cdss/ontology#"


class OntologyStore:
    def __init__(self, graph: Graph, namespace: str) -> None:
        self.graph = graph
        self.namespace = Namespace(namespace)
        self.graph.namespace_manager.bind("", self.namespace, replace=True)

    @classmethod
    def load(cls) -> "OntologyStore":
        graph = Graph()
        ontology_path = Path(__file__).resolve().parent.parent / "ontology" / "cdss.ttl"
        namespace = ONTOLOGY_NAMESPACE

        if ontology_path.exists():
            try:
                graph.parse(str(ontology_path), format="turtle")
                found_namespace: str | None = None
                ontology_subjects = list(graph.subjects(RDF.type, OWL.Ontology))
                if ontology_subjects:
                    found_namespace = str(ontology_subjects[0])
                for prefix, uri in graph.namespaces():
                    if prefix in ("", "cdss", "ontology"):
                        if found_namespace is None:
                            found_namespace = str(uri)
                        break
                if found_namespace:
                    namespace = found_namespace
            except Exception as exc:
                logger.warning("Could not parse ontology %s: %s", ontology_path, exc)
        else:
            logger.warning("Ontology not found at %s; using empty graph and fallback namespace %s", ontology_path, namespace)

        return cls(graph, namespace)
