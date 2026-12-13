from pydantic import BaseModel
from typing import Literal


class GuardrailResult(BaseModel):
    allowed: bool
    reason: str
    code: Literal[
        "VALID",
        "EMPTY_QUERY",
        "QUERY_TOO_LONG",
        "INVALID_QUERY",
        "PROMPT_INJECTION",
        "SENSITIVE_INFORMATION",
        "INVALID_FILTERS"
    ]
    sanitized_query: str | None = None


class OutputValidationResult(BaseModel):
    passed: bool
    violations: list[str] = []

class SemanticValidationResult(BaseModel):
    grounded: bool
    unsupported_claims: list[str]
    reason: str