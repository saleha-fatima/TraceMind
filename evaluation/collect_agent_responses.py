import argparse
import json
import time
from pathlib import Path

from app.workflows.graph import run_workflow

EVALUATION_DIR = Path(__file__).resolve().parent
GROUND_TRUTH_PATH = (EVALUATION_DIR / "agent_ground_truth.json")
OUTPUT_PATH = (EVALUATION_DIR / "agent_responses.jsonl")


def collect_response(case):
    start = time.perf_counter()
    try:
        state = run_workflow(case["query"])
        latency_ms = (time.perf_counter() - start) * 1000
        return {
            "id": case["id"],
            "query": case["query"],
            "route": state.get("route"),
            "report": state.get("investigation_report"),
            "tool_history": state.get("investigation_tool_history", []),
            "evidence": state.get("investigation_evidence", {}),
            "evidence_registry": state.get("investigation_evidence_registry", {}),
            "statistics": state.get("investigation_statistics", {}),
            "stop_reason": state.get("investigation_stop_reason"),
            "output_validation": state.get("output_validation", {}),
            "latency_ms": round(latency_ms, 2),
            "error": None
        }
    except Exception as error:
        return {
            "id": case["id"],
            "query": case["query"],
            "error": type(error).__name__,
            "latency_ms": round((time.perf_counter() - start) * 1000, 2)
        }


def main(limit=None):
    with open(GROUND_TRUTH_PATH, encoding="utf-8") as file:
        cases = json.load(file)
    if limit is not None:
        cases = cases[:limit]
    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        for index, case in enumerate(cases, start=1):
            print(f"\n[{index}/{len(cases)}] "
                  f"{case['id']}")
            print(case["query"])
            result = collect_response(case)
            file.write(json.dumps(result, ensure_ascii=False, default=str) + "\n")
            file.flush()
            if result["error"]:
                print("Error:", result["error"])
                continue
            print("Route:", result["route"])
            print("Statistics:", result["statistics"])
            print("Stop reason:", result["stop_reason"])
            print("Output validation:", result["output_validation"])
            print("Latency:", result["latency_ms"], "ms")
    print("\nResponses saved to:", OUTPUT_PATH)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    main(limit=args.limit)
