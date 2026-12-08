
from typing import Literal

from pydantic import BaseModel, Field


class EvidenceEvaluation(BaseModel):

    status: Literal[
        "sufficient",
        "partial",
        "insufficient"
    ] = Field(
        description="Whether the evidence can answer the query"
    )

    reason: str = Field(
        description="Brief explanation of the decision"
    )

    relevant_chunk_ids: list[str] = Field(
        description="IDs of chunks containing useful evidence"
    )

    missing_information: list[str] = Field(
        description="Information still needed to answer the query"
    )
