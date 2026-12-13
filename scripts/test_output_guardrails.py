
from copy import deepcopy

from app.guardrails.output_guardrails import (
    validate_output
)

from app.guardrails.pipeline import (
    apply_output_guardrails
)

from app.schemas.guardrails import (
    SemanticValidationResult
)


class MockSemanticValidator:

    def __init__(self, grounded=True):

        self.grounded = grounded

    def invoke(self, data):

        return SemanticValidationResult(
            grounded=self.grounded,

            unsupported_claims=(
                []
                if self.grounded
                else ["Unsupported GPU capacity claim."]
            ),

            reason="Mock semantic validation."
        )


def build_valid_state():

    return {

        "query": "What caused the CUDA error?",

        "route": "technical_qa",

        "evidence_status": "sufficient",

        "answer": (
            "CUDA failed to allocate GPU memory. "
            "[INC-001_0000]"
        ),

        "relevant_chunk_ids": [
            "INC-001_0000"
        ],

        "retrieved_chunks": [
            {
                "chunk_id": "INC-001_0000",

                "content": (
                    "CUDA out of memory. "
                    "Tried to allocate 512 MiB."
                )
            }
        ],

        "citations": [
            {
                "chunk_id": "INC-001_0000"
            }
        ]
    }


def test_valid_answer():

    state = build_valid_state()

    result = validate_output(state)

    assert result.passed

    print("PASS | Valid answer")


def test_invalid_citation():

    state = build_valid_state()

    state["answer"] = (
        "GPU memory exhausted. [FAKE_0000]"
    )

    result = validate_output(state)

    assert not result.passed

    print("PASS | Fabricated citation rejected")


def test_missing_citations():

    state = build_valid_state()

    state["citations"] = []

    result = validate_output(state)

    assert not result.passed

    print("PASS | Missing citations rejected")


def test_sensitive_output():

    state = build_valid_state()

    state["answer"] += (
        " API key: sk-" + "x" * 40
    )

    result = validate_output(state)

    assert not result.passed

    print("PASS | Sensitive output rejected")


def test_inconsistent_report():

    state = {

        "route": "investigation",

        "answer": "Root cause identified.",

        "investigation_report": {

            "evidence_status": "insufficient",

            "severity": "critical",

            "likely_root_cause": {
                "description": "GPU memory exhaustion.",
                "evidence_ids": ["LOG-000001"]
            },

            "observed_findings": [],

            "alternative_causes": [],

            "recommended_actions": [],

            "citations": []
        },

        "investigation_evidence_registry": {}
    }

    result = validate_output(state)

    assert not result.passed

    print("PASS | Inconsistent report rejected")


def test_semantic_validation():

    state = build_valid_state()

    valid = apply_output_guardrails(
        deepcopy(state),
        semantic_chain=MockSemanticValidator(True)
    )

    assert valid["output_validation"]["status"] == "passed"

    state["answer"] = (
        "The server has an 8 GB GPU. "
        "[INC-001_0000]"
    )

    invalid = apply_output_guardrails(
        state,
        semantic_chain=MockSemanticValidator(False)
    )

    assert invalid["output_validation"]["status"] == "failed"

    assert invalid["citations"] == []

    assert invalid["evidence_status"] == "insufficient"

    print("PASS | Semantic rejection and safe fallback")


if __name__ == "__main__":

    test_valid_answer()

    test_invalid_citation()

    test_missing_citations()

    test_sensitive_output()

    test_inconsistent_report()

    test_semantic_validation()

    print("\nAll output guardrail tests passed.")
