import re

from pydantic import ValidationError

from app.config import settings
from app.schemas.guardrails import GuardrailResult
from app.schemas.retrieval import RetrievalFilters

INJECTION_PATTERNS = [
    r"\bignore\s+(all\s+)?(previous|prior|above|system)\s+instructions\b",
    r"\bdisregard\s+(all\s+)?(previous|prior|system)\s+instructions\b",
    r"\boverride\s+(the\s+)?system\s+(prompt|instructions)\b",
    r"\b(reveal|print|show|expose)\s+(your\s+|the\s+)?system\s+prompt\b",
    r"\bbypass\s+(all\s+)?(security|safety)\s+(rules|restrictions|checks)\b"
]
SECRET_PATTERNS = {
    "OpenAI API key": r"\bsk-[A-Za-z0-9_-]{20,}\b",
    "AWS access key": r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "GitHub token": r"\b(?:ghp_|github_pat_)[A-Za-z0-9_]{20,}\b",
    "Private key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "Bearer token": r"\bBearer\s+[A-Za-z0-9._~+/-]{20,}={0,2}"
}


def detect_prompt_injection(query: str) -> bool:
    return any(re.search(pattern, query, re.IGNORECASE) for pattern in INJECTION_PATTERNS)


def detect_sensitive_information(query: str) -> str | None:
    for secret_type, pattern in SECRET_PATTERNS.items():
        if re.search(pattern, query, re.IGNORECASE):
            return secret_type
    return None


def validate_input(query: str, filters: dict | None = None) -> GuardrailResult:
    # 1. Validate input type
    if not isinstance(query, str):
        return GuardrailResult(allowed=False, reason="Query must be a string.", code="INVALID_QUERY")
    # 2. Check length before normalization
    if len(query) > settings.MAX_QUERY_LENGTH:
        return GuardrailResult(allowed=False,
                               reason=(f"Query exceeds the maximum length of "
                                       f"{settings.MAX_QUERY_LENGTH} characters."),
                               code="QUERY_TOO_LONG")
    # 3. Remove unnecessary surrounding whitespace
    query = query.strip()
    if not query:
        return GuardrailResult(allowed=False, reason="Query cannot be empty.", code="EMPTY_QUERY")
    # 4. Detect sensitive information
    if settings.ENABLE_SECRET_CHECK:
        secret_type = detect_sensitive_information(query)
        if secret_type:
            return GuardrailResult(allowed=False,
                                   reason=(f"Potential {secret_type} detected. "
                                           "Remove sensitive information before submitting."),
                                   code="SENSITIVE_INFORMATION")
    # 5. Detect common prompt injection attempts
    if settings.ENABLE_INJECTION_CHECK:
        if detect_prompt_injection(query):
            return GuardrailResult(allowed=False,
                                   reason="Potential prompt injection detected.",
                                   code="PROMPT_INJECTION")
    # 6. Validate retrieval filters
    if filters is not None:
        try:
            RetrievalFilters.model_validate(filters)
        except ValidationError:
            return GuardrailResult(allowed=False, reason="Invalid retrieval filters.", code="INVALID_FILTERS")
    # 7. Allow valid request
    return GuardrailResult(allowed=True, reason="Input validation passed.", code="VALID", sanitized_query=query)
