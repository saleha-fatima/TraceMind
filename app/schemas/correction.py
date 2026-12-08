
from pydantic import BaseModel, Field


class QueryRewrite(BaseModel):

    rewritten_query: str = Field(
        description="Improved standalone retrieval query",
        min_length=1
    )

    reason: str = Field(
        description="Reason for changing the retrieval query"
    )
