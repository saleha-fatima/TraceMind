
from app.guardrails.semantic_validator import (
    validate_semantically
)

from scripts.test_output_guardrails import (
    build_valid_state
)


state = build_valid_state()

print("TEST 1: Supported claim")

result = validate_semantically(state)

print(result.model_dump_json(indent=2))


print("\nTEST 2: Unsupported claim")

state["answer"] = (
    "The server has an 8 GB GPU and was "
    "processing 20 concurrent requests. "
    "[INC-001_0000]"
)

result = validate_semantically(state)

print(result.model_dump_json(indent=2))
