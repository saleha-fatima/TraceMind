from app.config import settings


def get_tool_name(entry):
    return (entry.get("tool") or entry.get("name") or entry.get("tool_name"))


def evaluate_tool_usage(case, response):
    history = response.get("tool_history", [])
    successful = [entry for entry in history if entry.get("status") == "success"]
    attempted = [entry for entry in history if entry.get("status") in ("success", "error")]
    rejected = [entry for entry in history if entry.get("status") == "rejected"]
    successful_tools = {get_tool_name(entry) for entry in successful if get_tool_name(entry)}
    attempted_tools = {get_tool_name(entry) for entry in attempted if get_tool_name(entry)}
    required_tools = set(case.get("required_tools", []))
    appropriate_tools = set(case.get("appropriate_tools", []))
    recall = (len(successful_tools & required_tools) / len(required_tools) if required_tools else None)
    precision = (len(attempted_tools & appropriate_tools) / len(attempted_tools) if attempted_tools else None)
    execution_success = (len(successful) / len(attempted) if attempted else None)
    measured_calls = [entry for entry in successful if entry.get("result_count") is not None]
    productive_calls = [entry for entry in measured_calls if entry["result_count"] > 0]
    return {
        "tool_selection_recall": recall,
        "tool_selection_precision": precision,
        "tool_execution_success_rate": (execution_success),
        "productive_tool_call_rate": (len(productive_calls) / len(measured_calls) if measured_calls else None),
        "attempted_tool_calls": len(attempted),
        "successful_tool_calls": len(successful),
        "rejected_tool_calls": len(rejected),
        "selected_tools": sorted(attempted_tools)
    }


def evaluate_log_retrieval(case, response):
    if case["should_abstain"]:
        return {"request_hit": None, "error_code_hit": None, "service_hit": None, "target_log_hit": None}
    evidence = response.get("evidence", {})
    logs = [log for timeline in evidence.get("request_timelines", []) for log in timeline.get("events", [])]
    logs.extend(evidence.get("ungrouped_logs", []))
    request_hit = any(log.get("request_id") == case["expected_request_id"] for log in logs)
    error_hit = any(log.get("error_code") == case["expected_error_code"] for log in logs)
    service_hit = any(log.get("service") == case["expected_service"] for log in logs)
    # Stronger check: all three identifiers must
    # occur together in the same retrieved log.
    target_hit = any(
        log.get("request_id") == case["expected_request_id"] and log.get("error_code") == case["expected_error_code"]
        and log.get("service") == case["expected_service"] for log in logs)
    return {
        "request_hit": int(request_hit),
        "error_code_hit": int(error_hit),
        "service_hit": int(service_hit),
        "target_log_hit": int(target_hit)
    }


def evaluate_historical_retrieval(case, response):
    if case["should_abstain"]:
        return None
    incidents = response.get("evidence", {}).get("historical_incidents", [])
    return int(any(chunk.get("document_id") == case["expected_incident_id"] for chunk in incidents))


def evaluate_citations(response):
    report = response.get("report") or {}
    registry = response.get("evidence_registry", {})
    items = [
        *report.get("observed_findings", []), *report.get("alternative_causes", []),
        *report.get("recommended_actions", [])
    ]
    root_cause = report.get("likely_root_cause")
    if root_cause:
        items.append(root_cause)
    cited_ids = {evidence_id for item in items for evidence_id in item.get("evidence_ids", [])}
    if not cited_ids:
        return None
    valid_ids = cited_ids & set(registry)
    return len(valid_ids) / len(cited_ids)


def evaluate_abstention(case, response):
    if not case["should_abstain"]:
        return None
    report = response.get("report")
    if not report:
        return 0
    return int(report.get("likely_root_cause") is None and report.get("evidence_status") in ("partial", "insufficient"))


def evaluate_execution_limits(response):
    statistics = response.get("statistics", {})
    iterations = statistics.get("iterations")
    tool_calls = statistics.get("tool_calls")
    if iterations is None or tool_calls is None:
        return None
    return int(iterations <= settings.MAX_AGENT_ITERATIONS and tool_calls <= settings.MAX_AGENT_TOOL_CALLS)
