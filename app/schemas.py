from pydantic import BaseModel, Field, field_validator


class EvaluateRequest(BaseModel):
    conditions: list[str]
    drugs: list[str] = Field(default_factory=list)
    egfr: float | None = None
    alt: float | None = None

    @field_validator("egfr", "alt")
    @classmethod
    def lab_must_not_be_negative(cls, value: float | None) -> float | None:
        if isinstance(value, bool):
            raise ValueError("must be a number or null")
        if value is not None and value < 0:
            raise ValueError("must be >= 0 or null")
        return value

    @field_validator("conditions", "drugs")
    @classmethod
    def deduplicate_ids(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(value))


class SparqlRequest(BaseModel):
    query: str

