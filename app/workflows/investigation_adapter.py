from app.workflows.investigation.graph import run_investigation
from app.workflows.investigation.reporter import build_insufficient_report
from app.workflows.state import TraceMindState
from app.workflows.investigation.reporter import build_evidence_registry


def requests_real_environment(query):
    normalized = query.lower()
    real_environment_terms = (
        "production", "live infrastructure", "live system",
        "my server", "our server"
    )
    demonstration_terms = ("demonstration", "demo logs", "synthetic")
    asks_about_real_environment = any(term in normalized for term in real_environment_terms)
    explicitly_requests_demo_data = any(term in normalized for term in demonstration_terms)
    return asks_about_real_environment and not explicitly_requests_demo_data

def format_report_as_answer(report):
    sections = [
        "## Incident Summary", report["incident_summary"], "\n## Severity", report["severity"].capitalize(),
        "\n## Evidence Status", report["evidence_status"].capitalize()
    ]
    root_cause = report.get("likely_root_cause")
    sections.append("\n## Likely Root Cause")
    if root_cause:
        references = ", ".join(root_cause["evidence_ids"])
        sections.append(root_cause["description"])
        sections.append(f"Confidence: {root_cause['confidence']}")
        sections.append(f"Evidence: [{references}]")
    else:
        sections.append("Insufficient evidence to determine "
                        "a likely root cause.")
    sections.append("\n## Observed Findings")
    for finding in report["observed_findings"]:
        references = ", ".join(finding["evidence_ids"])
        sections.append(f"- {finding['claim']} [{references}]")
    sections.append("\n## Recommended Actions")
    for action in report["recommended_actions"]:
        references = ", ".join(action["evidence_ids"])
        sections.append(f"- ({action['priority'].upper()}) "
                        f"{action['action']} [{references}]")
    sections.append("\n## Alternative Causes")
    for cause in report["alternative_causes"]:
        references = ", ".join(cause["evidence_ids"])
        sections.append(f"- {cause['description']} [{references}]")
    sections.append("\n## Missing Information")
    for item in report["missing_information"]:
        sections.append(f"- {item}")
    sections.append("\n## Limitations")
    for item in report["limitations"]:
        sections.append(f"- {item}")
    return "\n".join(sections)


def investigation_node(state: TraceMindState, investigation_graph=None):
    # Do not silently ignore parent retrieval filters.
    # Investigation tools do not support them yet.
    if state.get("filters"):
        reason = ("Investigation with parent retrieval "
                  "filters is not supported yet.")
        report = build_insufficient_report(state["query"], reason).model_dump()
        report["citations"] = []
        return {
            "answer": format_report_as_answer(report),
            "investigation_report": report,
            "citations": [],
            "evidence_status": "insufficient",
            "investigation_statistics": {
                "iterations": 0,
                "tool_calls": 0
            },
            "investigation_stop_reason": reason
        }
    if requests_real_environment(state["query"]):
        reason = ("Only demonstration evidence is available. "
                  "Production logs or monitoring data are required.")
        report = build_insufficient_report(state["query"], reason).model_dump()
        report["citations"] = []
        return {
            "answer": format_report_as_answer(report),
            "investigation_report": report,
            "citations": [],
            "evidence_status": "insufficient",
            "investigation_statistics": {"iterations": 0, "tool_calls": 0},
            "investigation_stop_reason": reason,
            "investigation_evidence_registry": {},
            "investigation_evidence": {},
            "investigation_tool_history": []
        }
    result = run_investigation(query=state["query"], graph=investigation_graph)
    report = result["report"]
    statistics = {
        "iterations": result["iteration_count"],
        "tool_calls": result["tool_call_count"],
        **result["correlated_evidence"]["statistics"]
    }
    return {
        "answer": format_report_as_answer(report),
        "investigation_report": report,
        "citations": report["citations"],
        "evidence_status": report["evidence_status"],
        "investigation_statistics": statistics,
        "investigation_stop_reason": result["stop_reason"],
        "investigation_evidence_registry": build_evidence_registry(result),
        "investigation_evidence": result["correlated_evidence"],
        "investigation_tool_history": result["tool_history"],
    }
