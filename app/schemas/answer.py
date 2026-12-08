
from pydantic import BaseModel, Field


class GeneratedAnswer(BaseModel):

    answer: str = Field(
        description=(
            "Evidence-grounded answer with inline "
            "chunk ID citations"
        )
    )

    cited_chunk_ids: list[str] = Field(
        description="Chunk IDs cited in the answer"
    )
