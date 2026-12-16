import argparse
import json
import time
from pathlib import Path

from app.workflows.graph import run_workflow

EVALUATION_DIR = Path(__file__).resolve().parent
GROUND_TRUTH_PATH = (EVALUATION_DIR / "qa_ground_truth.json")
OUTPUT_PATH = (EVALUATION_DIR / "qa_responses.jsonl")


def load_ground_truth():
    with open(GROUND_TRUTH_PATH, encoding="utf-8") as file:
        return json.load(file)


def collect_context(state):
    retrieved_chunks = state.get("retrieved_chunks", [])
    relevant_ids = set(state.get("relevant_chunk_ids", []))
    cited_ids = {citation["chunk_id"] for citation in state.get("citations", []) if "chunk_id" in citation}
    generation_context = [chunk["content"] for chunk in retrieved_chunks if chunk["chunk_id"] in relevant_ids]
    cited_context = [chunk["content"] for chunk in retrieved_chunks if chunk["chunk_id"] in cited_ids]
    return {
        "retrieved_contexts": generation_context,
        "all_retrieved_contexts": [chunk["content"] for chunk in retrieved_chunks],
        "cited_contexts": cited_context
    }


def collect_response(case):
    start = time.perf_counter()
    try:
        state = run_workflow(case["question"])
        latency_ms = (time.perf_counter() - start) * 1000
        context = collect_context(state)
        return {
            "id": case["id"],
            "technology": case["technology"],
            "difficulty": case["difficulty"],
            "user_input": case["question"],
            "reference": case["reference"],
            "response": state.get("answer", ""),
            **context, "route": state.get("route"),
            "evidence_status": state.get("evidence_status"),
            "retry_count": state.get("retry_count", 0),
            "citation_count": len(state.get("citations", [])),
            "output_validation": state.get("output_validation", {}),
            "latency_ms": round(latency_ms, 2),
            "error": None
        }
    except Exception as error:
        return {
            "id": case["id"],
            "technology": case["technology"],
            "difficulty": case["difficulty"],
            "user_input": case["question"],
            "reference": case["reference"],
            "error": type(error).__name__,
            "latency_ms": round((time.perf_counter() - start) * 1000, 2)
        }


def main(limit=None):
    cases = load_ground_truth()
    if limit is not None:
        cases = cases[:limit]
    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        for index, case in enumerate(cases, start=1):
            print(f"\n[{index}/{len(cases)}] "
                  f"{case['id']}")
            print(case["question"])
            result = collect_response(case)
            file.write(json.dumps(result, ensure_ascii=False) + "\n")
            file.flush()
            if result["error"]:
                print("Error:", result["error"])
                continue
            print("Route:", result["route"])
            print("Evidence:", result["evidence_status"])
            print("Validation:", result["output_validation"].get("status"))
            print("Context chunks:", len(result["retrieved_contexts"]))
            print("Latency:", result["latency_ms"], "ms")
    print(f"\nResponses saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    main(limit=args.limit)
