import json
from collections import defaultdict
from datetime import datetime

from langchain_core.messages import ToolMessage

from app.workflows.investigation.state import InvestigationState


def extract_tool_evidence(messages):
    logs = {}
    chunks = {}
    for message in messages:
        if not isinstance(message, ToolMessage):
            continue
        if message.status == "error":
            continue
        try:
            result = json.loads(message.content)
        except (json.JSONDecodeError, TypeError):
            continue
        if not isinstance(result, dict):
            continue
        for log in result.get("logs", []):
            log_id = log["log_id"]
            logs[log_id] = log
        for chunk in result.get("chunks", []):
            chunk_id = chunk["chunk_id"]
            chunks[chunk_id] = chunk
    return list(logs.values()), list(chunks.values())


def group_logs_by_request(logs):
    request_groups = defaultdict(list)
    ungrouped_logs = []
    for log in logs:
        request_id = log.get("request_id")
        if request_id:
            request_groups[request_id].append(log)
        else:
            ungrouped_logs.append(log)
    return dict(request_groups), ungrouped_logs


def sort_logs_chronologically(logs):
    return sorted(logs,
                  key=lambda log: (datetime.fromisoformat(log["timestamp"].replace("Z", "+00:00")), log["log_id"]))


def build_request_timelines(request_groups):
    timelines = []
    for request_id, logs in request_groups.items():
        ordered_logs = sort_logs_chronologically(logs)
        error_codes = sorted({log["error_code"] for log in ordered_logs if log.get("error_code")})
        services = sorted({log["service"] for log in ordered_logs})
        timelines.append({
            "request_id": request_id,
            "services": services,
            "error_codes": error_codes,
            "first_observed_event": ordered_logs[0]["timestamp"],
            "last_observed_event": ordered_logs[-1]["timestamp"],
            "event_count": len(ordered_logs),
            "events": ordered_logs
        })
    return timelines


def correlate_evidence(state: InvestigationState):
    logs, chunks = extract_tool_evidence(state.get("messages", []))
    request_groups, ungrouped_logs = (group_logs_by_request(logs))
    timelines = build_request_timelines(request_groups)
    historical_incidents = [chunk for chunk in chunks if chunk["source_type"] == "historical_incident"]
    technical_docs = [chunk for chunk in chunks if chunk["source_type"] == "technical_documentation"]
    correlated_evidence = {
        "request_timelines": timelines,
        "ungrouped_logs": (sort_logs_chronologically(ungrouped_logs)),
        "historical_incidents": historical_incidents,
        "technical_documentation": technical_docs,
        "statistics": {
            "unique_logs": len(logs),
            "unique_chunks": len(chunks),
            "unique_requests": len(request_groups),
            "historical_chunks": len(historical_incidents),
            "technical_chunks": len(technical_docs)
        }
    }
    return {"collected_logs": logs, "collected_chunks": chunks, "correlated_evidence": correlated_evidence}
