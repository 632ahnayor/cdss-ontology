from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from rdflib.plugins.sparql import prepareQuery

from app.dummy import evaluate_dummy
from app.engine import evaluate as evaluate_real
from app.rules import ensure_rule_ids
from app.schemas import EvaluateRequest, SparqlRequest
from app.store import get_catalog, get_rules, get_store, shorten


@asynccontextmanager
async def lifespan(app: FastAPI):
    store = get_store()
    ensure_rule_ids(store)
    yield


app = FastAPI(title="CDSS Ontology Backend", lifespan=lifespan)


def _unprocessable_detail(
    message: str,
    *,
    unknown_drugs: list[str] | None = None,
    unknown_conditions: list[str] | None = None,
    errors: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    return {
        "detail": {
            "message": message,
            "unknown_drugs": unknown_drugs or [],
            "unknown_conditions": unknown_conditions or [],
            "errors": errors or [],
        }
    }


@app.exception_handler(RequestValidationError)
def request_validation_handler(request: Request, exc: RequestValidationError):
    errors = [
        {
            "field": ".".join(str(item) for item in error["loc"] if item != "body"),
            "message": error["msg"],
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content=_unprocessable_detail("Input tidak valid", errors=errors),
    )


@app.post("/api/evaluate")
def evaluate(request: EvaluateRequest):
    catalog = get_catalog()
    known_drugs = {item["id"] for item in catalog["drugs"]}
    known_conditions = {item["id"] for item in catalog["conditions"]}

    if not request.drugs:
        return JSONResponse(
            status_code=422,
            content=_unprocessable_detail("Daftar obat tidak boleh kosong"),
        )

    unknown_drugs = sorted(set(request.drugs) - known_drugs)
    unknown_conditions = sorted(set(request.conditions) - known_conditions)
    if unknown_drugs or unknown_conditions:
        return JSONResponse(
            status_code=422,
            content=_unprocessable_detail(
                "Terdapat ID obat atau kondisi yang tidak dikenal",
                unknown_drugs=unknown_drugs,
                unknown_conditions=unknown_conditions,
            ),
        )

    if os.getenv("CDSS_DUMMY") == "1":
        response, matched = evaluate_dummy(
            request.conditions,
            request.drugs,
            request.egfr,
            request.alt,
        )
        headers = {"X-CDSS-Dummy": "true"}
        if not matched:
            headers["X-CDSS-Dummy-Match"] = "unmatched"
        return JSONResponse(content=response, headers=headers)

    response = evaluate_real(
        request.conditions,
        request.drugs,
        request.egfr,
        request.alt,
    )
    return JSONResponse(content=response)


@app.get("/api/catalog")
def catalog():
    return get_catalog()


@app.get("/api/rules")
def rules():
    return get_rules()


@app.post("/api/sparql")
def sparql(request: SparqlRequest):
    store = get_store()
    try:
        parsed = prepareQuery(
            request.query,
            initNs={"": str(store.namespace)},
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
        result = store.graph.query(
            parsed,
            initNs={"": str(store.namespace)},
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
            row_data[str(variable)] = shorten(value, store.namespace)
        rows.append(row_data)
    return {"vars": variables, "rows": rows}


static_directory = Path(__file__).resolve().parent / "static"
if static_directory.is_dir():
    app.mount("/", StaticFiles(directory=str(static_directory), html=True), name="static")
else:
    @app.get("/", response_class=HTMLResponse)
    def root():
        return (
            "<html><head><title>CDSS</title></head>"
            "<body><h1>CDSS</h1>"
            "<p>Backend dummy. UI statis belum tersedia.</p></body></html>"
        )
import os
