
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.config import settings
from app.schemas.retrieval import RetrievalFilters


class QueryRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    query: str = Field(
        min_length=1,
        max_length=settings.MAX_QUERY_LENGTH
    )

    filters: RetrievalFilters | None = None


class QueryResponse(BaseModel):

    request_id: str

    route: Literal[
        "technical_qa",
        "investigation",
        "out_of_scope"
    ]

    answer: str

    evidence_status: str | None = None

    citations: list[dict[str, Any]] = Field(
        default_factory=list
    )

    investigation_report: dict[str, Any] | None = None

    statistics: dict[str, Any] = Field(
        default_factory=dict
    )

    output_validation: dict[str, Any] = Field(
        default_factory=dict
    )

    latency_ms: float
