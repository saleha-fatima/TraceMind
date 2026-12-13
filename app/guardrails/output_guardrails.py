import json
import re

from app.guardrails.input_guardrails import detect_sensitive_information
from app.schemas.guardrails import OutputValidationResult


def validate_technical_answer(state):
    violations = []
    answer = state.get("answer", "")
    citations = state.get("citations", [])
    retrieved_chunks = state.get("retrieved_chunks", [])
    evidence_status = state.get("evidence_status")
    relevant_ids = set(state.get("relevant_chunk_ids", []))
    available_ids = {chunk["chunk_id"] for chunk in retrieved_chunks if chunk["chunk_id"] in relevant_ids}
    citation_ids = {citation["chunk_id"] for citation in citations}
    # Extract inline citations such as [INC-001_0000]
    inline_ids = set(re.findall(r"\[([A-Za-z0-9_-]+_\d+)\]", answer))
    if not answer.strip():
        violations.append("Generated answer is empty.")
    if citation_ids - available_ids:
        violations.append("Answer references unavailable evidence.")
    if inline_ids - available_ids:
        violations.append("Answer contains invalid inline citations.")
    if inline_ids != citation_ids:
        violations.append("Inline citations and citation metadata differ.")
    if evidence_status in ("sufficient", "partial"):
        if not citation_ids:
            violations.append("Evidence-backed answer has no citations.")
    if evidence_status == "insufficient" and citations:
        violations.append("Insufficient-evidence response contains citations.")
    return violations


def validate_investigation_report(state):
    violations = []
    report = state.get("investigation_report")
    if not report:
        return ["Investigation report is missing."]
    status = report.get("evidence_status")
    root_cause = report.get("likely_root_cause")
    findings = report.get("observed_findings", [])
    alternatives = report.get("alternative_causes", [])
    actions = report.get("recommended_actions", [])
    registry = state.get("investigation_evidence_registry", {})
    citations = report.get("citations", [])
    citation_ids = {citation["evidence_id"] for citation in citations}
    available_ids = set(registry)
    if citation_ids - available_ids:
        violations.append("Report references unavailable evidence.")
    if status == "insufficient":
        if root_cause is not None:
            violations.append("Insufficient evidence cannot support "
                              "a likely root cause.")
        if report.get("severity") != "unknown":
            violations.append("Insufficient evidence requires unknown severity.")
    if status == "sufficient" and not findings:
        violations.append("Sufficient evidence requires observed findings.")
    if root_cause:
        root_ids = root_cause.get("evidence_ids", [])
        has_log_evidence = any(
            registry.get(evidence_id, {}).get("source_type") == "application_log" for evidence_id in root_ids)
        if not has_log_evidence:
            violations.append("Root cause hypothesis lacks incident log evidence.")
    items = [*findings, *alternatives, *actions]
    if root_cause:
        items.append(root_cause)
    referenced_ids = set()
    for item in items:
        evidence_ids = set(item.get("evidence_ids", []))
        referenced_ids.update(evidence_ids)
        if not evidence_ids:
            violations.append("Report claim has no supporting evidence.")
        if evidence_ids - available_ids:
            violations.append("Report claim references unknown evidence.")
    for finding in findings:
        has_log_evidence = any(
            registry.get(evidence_id, {}).get("source_type") == "application_log"
            for evidence_id in finding.get("evidence_ids", []))
        if not has_log_evidence:
            violations.append("Observed finding lacks log evidence.")
    if referenced_ids != citation_ids:
        violations.append("Report citations do not match referenced evidence.")
    return violations


def validate_output(state) -> OutputValidationResult:
    violations = []
    route = state.get("route")
    if route == "technical_qa":
        violations.extend(validate_technical_answer(state))
    elif route == "investigation":
        violations.extend(validate_investigation_report(state))
    # Scan user-visible output, including structured reports.
    output = json.dumps(
        {
            "answer": state.get("answer", ""),
            "citations": state.get("citations", []),
            "report": state.get("investigation_report")
        },
        default=str)
    secret_type = detect_sensitive_information(output)
    if secret_type:
        violations.append(f"Potential {secret_type} detected in output.")
    return OutputValidationResult(passed=not violations, violations=list(dict.fromkeys(violations)))
