from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RetrievalToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=1000, description="Technical search query")
    source: Literal["fastapi", "pytorch", "postgresql", "docker", "aws_lambda"] | None = Field(
        default=None, description="Optional technology filter")
    top_k: int = Field(default=5, ge=1, le=10, description="Maximum number of retrieved chunks")
