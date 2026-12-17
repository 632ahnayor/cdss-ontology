import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from rdflib import URIRef
from rdflib.plugins.sparql import prepareQuery

from app.dummy import (
    CONDITIONS,
    DRUGS,
    RULES,
    evaluate_dummy,
)
from app.schemas import EvaluateRequest, SparqlRequest
from app.store import OntologyStore


logger = logging.getLogger(__name__)
ontology_store = OntologyStore.load()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global ontology_store
    ontology_store = OntologyStore.load()
    yield


app = FastAPI(title="CDSS Ontology Backend", lifespan=lifespan)


@app.post("/api/evaluate")
async def evaluate(request: EvaluateRequest, http_request: Request):
    if not request.drugs:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Daftar obat tidak boleh kosong",
                "unknown_drugs": [],
                "unknown_conditions": [],
            },
        )

    unknown_drugs = sorted(set(request.drugs) - set(DRUGS))
    unknown_conditions = sorted(set(request.conditions) - set(CONDITIONS))
    if unknown_drugs or unknown_conditions:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Terdapat ID obat atau kondisi yang tidak dikenal",
                "unknown_drugs": unknown_drugs,
                "unknown_conditions": unknown_conditions,
            },
        )

    response, matched = evaluate_dummy(
        request.conditions,
        request.drugs,
        request.egfr,
        request.alt,
    )
    headers = {"X-CDSS-Dummy": "true"}
    if not matched:
        headers["X-CDSS-Dummy-Match"] = "unmatched"
    return _JSONResponse(response, headers=headers)


class _JSONResponse:
    def __new__(cls, content: Any, headers: dict[str, str] | None = None):
        from fastapi.responses import JSONResponse
        return JSONResponse(content=content, headers=headers)


@app.get("/api/catalog")
async def catalog():
    return {
        "drugs": [
            {"id": drug_id, "label": drug_id, "group": group}
            for drug_id, group in DRUGS.items()
        ],
        "conditions": [
            {"id": condition_id, "label": label, "group": group}
            for condition_id, (label, group) in CONDITIONS.items()
        ],
    }


@app.get("/api/rules")
async def rules():
    return RULES


def _shorten(value: Any) -> str:
    if isinstance(value, URIRef):
        namespace = str(ontology_store.namespace)
        text = str(value)
        if text.startswith(namespace):
            return text[len(namespace):]
    return str(value)


@app.post("/api/sparql")
async def sparql(request: SparqlRequest):
    try:
        parsed = prepareQuery(
            request.query,
            initNs={"": str(ontology_store.namespace)},
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Query SPARQL gagal diparse: {exc}") from exc

    query_name = getattr(getattr(parsed, "algebra", None), "name", None)
    if query_name not in ("SelectQuery", "AskQuery"):
        raise HTTPException(
            status_code=400,
            detail="Hanya query SELECT dan ASK yang diperbolehkan",
        )

    try:
        result = ontology_store.graph.query(
            parsed,
            initNs={"": str(ontology_store.namespace)},
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Query SPARQL gagal dijalankan: {exc}") from exc

    if query_name == "AskQuery":
        return {"boolean": bool(result.askAnswer)}

    variables = [str(variable) for variable in (result.vars or [])]
    rows = []
    for row in list(result)[:1000]:
        row_data = {}
        for variable, value in zip(result.vars or [], row):
            row_data[str(variable)] = _shorten(value)
        rows.append(row_data)
    return {"vars": variables, "rows": rows}


static_directory = Path(__file__).resolve().parent / "static"
if static_directory.is_dir():
    app.mount("/", StaticFiles(directory=str(static_directory), html=True), name="static")
else:
    @app.get("/", response_class=HTMLResponse)
    async def root():
        return (
            "<html><head><title>CDSS</title></head>"
            "<body><h1>CDSS</h1>"
            "<p>Backend dummy. UI statis belum tersedia.</p></body></html>"
        )
