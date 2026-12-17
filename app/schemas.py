from typing import Annotated

from pydantic import BaseModel, Field, StrictFloat, field_validator


StrictLab = Annotated[
    StrictFloat,
    Field(allow_inf_nan=False, ge=0),
]


class EvaluateRequest(BaseModel):
    conditions: list[str]
    drugs: list[str] = Field(default_factory=list)
    egfr: StrictLab | None = None
    alt: StrictLab | None = None

    @field_validator("conditions", "drugs")
    @classmethod
    def deduplicate_ids(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(value))


class SparqlRequest(BaseModel):
    query: str

