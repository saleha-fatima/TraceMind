
import logging

from app.config import settings

from app.guardrails.output_guardrails import (
    validate_output
)

from app.guardrails.semantic_validator import (
    validate_semantically
)

from app.workflows.investigation.reporter import (
    build_insufficient_report
)

from app.workflows.investigation_adapter import (
    format_report_as_answer
)


logger = logging.getLogger(__name__)


def build_safe_fallback(state, reason):

    fallback = {
        **state,

        "answer": (
            "I could not produce a sufficiently reliable "
            "response from the available evidence. "
            "Please provide more relevant information "
            "or try again."
        ),

        "citations": [],

        "evidence_status": "insufficient",

        "output_validation": {
            "status": "failed",
            "reason": reason
        }
    }

    if state.get("route") == "investigation":

        report = build_insufficient_report(
            "Investigation could not be validated.",
            "The generated report failed output validation."
        ).model_dump()

        report["citations"] = []

        fallback["investigation_report"] = report

        fallback["answer"] = format_report_as_answer(
            report
        )

    return fallback


def apply_output_guardrails(state, semantic_chain=None):

    if not settings.ENABLE_OUTPUT_GUARDRAILS:

        return {
            **state,
            "output_validation": {
                "status": "disabled"
            }
        }

    # Layer 1: Deterministic validation

    deterministic = validate_output(state)

    if not deterministic.passed:

        logger.warning(
            "Deterministic output validation failed: %s",
            deterministic.violations
        )

        return build_safe_fallback(
            state,
            "Deterministic validation failed: " + "; ".join(deterministic.violations)
        )

    # Layer 2: Semantic validation

    should_validate = (

        settings.ENABLE_SEMANTIC_VALIDATION

        and state.get("route") in (
            "technical_qa",
            "investigation"
        )

        and (
            state.get("evidence_status") != "insufficient"
            or bool(state.get("citations"))
        )
    )

    if should_validate:

        try:

            semantic = validate_semantically(
                state,
                chain=semantic_chain
            )

        except Exception as error:

            logger.warning(
                "Semantic validation unavailable: %s",
                type(error).__name__
            )

            return build_safe_fallback(
                state,
                "Semantic validation unavailable."
            )

        if not semantic.grounded or semantic.unsupported_claims:

            logger.warning(
                "Semantic validation rejected response."
            )

            return build_safe_fallback(
                state,
                "Semantic validation failed."
            )

    return {
        **state,

        "output_validation": {
            "status": "passed",
            "deterministic_passed": True,
            "semantic_checked": should_validate
        }
    }
