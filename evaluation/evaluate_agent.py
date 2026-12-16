import json
from pathlib import Path

import pandas as pd

from evaluation.agent_metrics import (evaluate_abstention, evaluate_citations, evaluate_execution_limits,
                                      evaluate_historical_retrieval, evaluate_log_retrieval, evaluate_tool_usage)
from evaluation.root_cause_evaluator import evaluate_root_cause

EVALUATION_DIR = Path(__file__).resolve().parent
METRIC_COLUMNS = [
    "routing_accuracy", "tool_selection_recall", "tool_selection_precision", "tool_execution_success_rate",
    "productive_tool_call_rate",
    "request_hit", "error_code_hit", "service_hit", "target_log_hit", "historical_incident_hit", "citation_validity",
    "root_cause_score", "root_cause_grounded", "abstention_accuracy", "execution_limit_compliance"
]


def load_data():
    with open(EVALUATION_DIR / "agent_ground_truth.json", encoding="utf-8") as file:
        cases = {case["id"]: case for case in json.load(file)}
    with open(EVALUATION_DIR / "agent_responses.jsonl", encoding="utf-8") as file:
        responses = [json.loads(line) for line in file if line.strip()]
    return cases, responses


def evaluate_case(case, response):
    row = {
        "id": case["id"],
        "case_type": case["case_type"],
        "query": case["query"],
        "error": response.get("error"),
        "latency_ms": response.get("latency_ms"),
        "routing_accuracy": int(response.get("route") == case["expected_route"]),
        "guardrail_rejected": int(response.get("output_validation", {}).get("status") == "failed")
    }
    # Initialize missing metrics.
    for metric in METRIC_COLUMNS:
        row.setdefault(metric, None)
    if response.get("error"):
        return row
    if not row["routing_accuracy"]:
        if case["should_abstain"]:
            row["abstention_accuracy"] = 0
        else:
            row["root_cause_score"] = 0.0
        return row
    row.update(evaluate_tool_usage(case, response))
    row.update(evaluate_log_retrieval(case, response))
    row["historical_incident_hit"] = (evaluate_historical_retrieval(case, response))
    row["citation_validity"] = (evaluate_citations(response))
    row["abstention_accuracy"] = (evaluate_abstention(case, response))
    row["execution_limit_compliance"] = (evaluate_execution_limits(response))
    try:
        row.update(evaluate_root_cause(case, response))
        row["judge_error"] = None
    except Exception as error:
        row["judge_error"] = type(error).__name__
    statistics = response.get("statistics", {})
    row["iterations"] = statistics.get("iterations")
    row["tool_calls"] = statistics.get("tool_calls")
    report = response.get("report") or {}
    row["generated_root_cause"] = (report.get("likely_root_cause") or {}).get("description")
    row["expected_root_cause"] = case.get("expected_root_cause")
    return row


def build_summary(df):
    successful = df[df["error"].isna()]
    known = df[df["case_type"] == "known_incident"]
    negative = df[df["case_type"] == "missing_evidence"]
    summary = {
        "total_cases": len(df),
        "successful_executions": len(successful),
        "known_incidents": len(known),
        "missing_evidence_cases": len(negative),
        "guardrail_rejections": int(df["guardrail_rejected"].sum()),
        "average_latency_ms": (round(float(successful["latency_ms"].mean()), 2) if len(successful) else None),
        "metrics": {}
    }
    for metric in METRIC_COLUMNS:
        values = pd.to_numeric(df[metric], errors="coerce").dropna()
        summary["metrics"][metric] = {
            "mean": (round(float(values.mean()), 4) if len(values) else None),
            "scored_cases": len(values)
        }
    for column in ["iterations", "tool_calls"]:
        if column in df:
            values = pd.to_numeric(df[column], errors="coerce").dropna()
            summary[f"average_{column}"] = (round(float(values.mean()), 2) if len(values) else None)
    # End-to-end scores count failed or unscored
    # cases as zero, rather than silently excluding them.
    summary["end_to_end_root_cause_score"] = (round(
        float(pd.to_numeric(known["root_cause_score"], errors="coerce").fillna(0).mean()), 4) if len(known) else None)
    summary["end_to_end_abstention_accuracy"] = (round(
        float(pd.to_numeric(negative["abstention_accuracy"], errors="coerce").fillna(0).mean()), 4)
                                                 if len(negative) else None)
    return summary


def main():
    cases, responses = load_data()
    rows = []
    for index, response in enumerate(responses, start=1):
        case = cases[response["id"]]
        print(f"\n[{index}/{len(responses)}] "
              f"Evaluating {case['id']}")
        result = evaluate_case(case, response)
        rows.append(result)
        print("Root cause score:", result.get("root_cause_score"))
        print("Target log hit:", result.get("target_log_hit"))
        print("Abstention:", result.get("abstention_accuracy"))
    df = pd.DataFrame(rows)
    df.to_csv(EVALUATION_DIR / "agent_results.csv", index=False)
    summary = build_summary(df)
    with open(EVALUATION_DIR / "agent_summary.json", "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2, allow_nan=False)
    print("\nAGENTIC EVALUATION SUMMARY")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
