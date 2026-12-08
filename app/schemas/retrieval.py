
from typing import Literal

from pydantic import BaseModel, ConfigDict


class RetrievalFilters(BaseModel):

    model_config = ConfigDict(extra="forbid")

    source: Literal[
        "fastapi",
        "pytorch",
        "postgresql",
        "docker",
        "aws_lambda"
    ] | None = None

    source_type: Literal[
        "technical_documentation",
        "historical_incident"
    ] | None = None

    document_id: str | None = None

    service: str | None = None

    severity: str | None = None

    error_code: str | None = None
