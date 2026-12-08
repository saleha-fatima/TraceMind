
from typing import Literal

from pydantic import BaseModel, Field


class RoutingDecision(BaseModel):

    route: Literal[
        "technical_qa",
        "investigation",
        "out_of_scope"
    ] = Field(
        description="The selected workflow route"
    )

    reason: str = Field(
        description="Brief explanation of the routing decision"
    )
