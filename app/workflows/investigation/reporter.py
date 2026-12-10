import json
from functools import lru_cache

from app.llm.client import get_llm
from app.prompts.investigation import REPORT_GENERATION_PROMPT
from app.schemas.investigation import InvestigationReport
from app.workflows.investigation.state import InvestigationState


@lru_cache(maxsize=1)
def get_report_chain():
    return (REPORT_GENERATION_PROMPT | get_llm().with_structured_output(InvestigationReport))


def build_evidence_registry(state):
    registry = {}
    for log in state.get("collected_logs", []):
        registry[log["log_id"]] = {
            "evidence_id": log["log_id"],
            "source_type": "application_log",
            "service": log["service"],
            "timestamp": log["timestamp"],
            "message": log["message"],
            "synthetic": log["synthetic"]
        }
    for chunk in state.get("collected_chunks", []):
        registry[chunk["chunk_id"]] = {
            "evidence_id": chunk["chunk_id"],
            "document_id": chunk["document_id"],
            "source_type": chunk["source_type"],
            "title": chunk["title"],
            "source": chunk["source"],
            "url": chunk.get("url"),
            "synthetic": chunk.get("synthetic", False)
        }
    return registry


def get_cited_items(report):
    items = [*report.observed_findings, *report.alternative_causes, *report.recommended_actions]
    if report.likely_root_cause is not None:
        items.append(report.likely_root_cause)
    return items


def validate_report_citations(report, registry):
    cited_ids = set()
    for item in get_cited_items(report):
        cited_ids.update(item.evidence_ids)
    invalid_ids = cited_ids - set(registry)
    if invalid_ids:
        raise ValueError(f"Unknown evidence IDs: {sorted(invalid_ids)}")
    # Observed findings must reference application logs,
    # not only documentation or historical examples.
    for finding in report.observed_findings:
        has_log_evidence = any(registry[evidence_id]["source_type"] == "application_log"
                               for evidence_id in finding.evidence_ids)
        if not has_log_evidence:
            raise ValueError("Observed finding lacks log evidence.")
    return [registry[evidence_id] for evidence_id in sorted(cited_ids)]


def build_insufficient_report(query, reason):
    return InvestigationReport(incident_summary=query,
                               evidence_status="insufficient",
                               severity="unknown",
                               observed_findings=[],
                               likely_root_cause=None,
                               alternative_causes=[],
                               recommended_actions=[],
                               missing_information=["Relevant and reliable incident evidence."],
                               limitations=[reason])


def generate_investigation_report(state: InvestigationState, chain=None):
    registry = build_evidence_registry(state)
    if not registry:
        report = build_insufficient_report(state["query"], "No supporting evidence was collected.")
        return {"report": {**report.model_dump(), "citations": []}}
    if chain is None:
        chain = get_report_chain()
    report = chain.invoke({
        "query": state["query"],
        "evidence": json.dumps(state["correlated_evidence"], default=str),
        "stop_reason": state.get("stop_reason", "Unknown")
    })
    try:
        citations = validate_report_citations(report, registry)
    except ValueError:
        report = build_insufficient_report(state["query"], "Generated report failed citation validation.")
        citations = []
    report_data = report.model_dump()
    if any(item.get("synthetic") for item in registry.values()):
        report_data["limitations"].append("Synthetic demonstration data was used. "
                                          "This report does not establish the state "
                                          "of the user's real infrastructure.")
    return {"report": {**report_data, "citations": citations}}
