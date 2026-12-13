import json
from functools import lru_cache

from app.config import settings
from app.llm.client import get_llm
from app.prompts.validation import OUTPUT_VALIDATION_PROMPT
from app.schemas.guardrails import SemanticValidationResult


@lru_cache(maxsize=1)
def get_validation_chain():
    return (OUTPUT_VALIDATION_PROMPT | get_llm().with_structured_output(SemanticValidationResult))


def prepare_validation_data(state):
    route = state["route"]
    if route == "technical_qa":
        citation_ids = {citation["chunk_id"] for citation in state.get("citations", [])}
        evidence = [chunk for chunk in state.get("retrieved_chunks", []) if chunk["chunk_id"] in citation_ids]
        response = state["answer"]
    elif route == "investigation":
        report = state["investigation_report"]
        citation_ids = {citation["evidence_id"] for citation in report.get("citations", [])}
        correlated = state.get("investigation_evidence", {})
        logs = [
            log for timeline in correlated.get("request_timelines", []) for log in timeline["events"]
            if log["log_id"] in citation_ids
        ]
        logs.extend([log for log in correlated.get("ungrouped_logs", []) if log["log_id"] in citation_ids])
        chunks = [
            chunk
            for chunk in (correlated.get("historical_incidents", []) + correlated.get("technical_documentation", []))
            if chunk["chunk_id"] in citation_ids
        ]
        evidence = {"application_logs": logs, "retrieved_chunks": chunks}
        response = json.dumps(report, default=str)
    else:
        return None
    return {"query": state["query"], "response": response, "evidence": json.dumps(evidence, default=str)}


def validate_semantically(state, chain=None):
    data = prepare_validation_data(state)
    if data is None:
        return SemanticValidationResult(grounded=True,
                                        unsupported_claims=[],
                                        reason="Semantic validation not required.")
    total_length = sum(len(value) for value in data.values())
    if total_length > settings.MAX_VALIDATION_CONTEXT_CHARS:
        return SemanticValidationResult(grounded=False,
                                        unsupported_claims=[],
                                        reason="Validation context exceeds configured limit.")
    if chain is None:
        chain = get_validation_chain()
    return chain.invoke(data)
