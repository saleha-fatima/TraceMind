import json
from pathlib import Path

import pandas as pd
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from ragas import EvaluationDataset, evaluate
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import (FactualCorrectness, Faithfulness, LLMContextPrecisionWithReference, LLMContextRecall,
                           ResponseRelevancy)
from ragas.run_config import RunConfig

from app.config import settings

EVALUATION_DIR = Path(__file__).resolve().parent
RESPONSES_PATH = (EVALUATION_DIR / "qa_responses.jsonl")


def load_responses():
    with open(RESPONSES_PATH, encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def build_evaluator():
    llm = ChatOpenAI(model=settings.EVALUATION_LLM_MODEL,
                     api_key=settings.OPENAI_API_KEY,
                     temperature=0,
                     timeout=60,
                     max_retries=2)
    embeddings = OpenAIEmbeddings(model=settings.EVALUATION_EMBEDDING_MODEL, api_key=settings.OPENAI_API_KEY)
    return (LangchainLLMWrapper(llm), LangchainEmbeddingsWrapper(embeddings))


def prepare_dataset(records):
    eligible_records = []
    samples = []
    for record in records:
        if record.get("error"):
            continue
        if record.get("route") != "technical_qa":
            continue
        if not record.get("retrieved_contexts"):
            continue
        if not record.get("response", "").strip():
            continue
        eligible_records.append(record)
        samples.append({
            "user_input": record["user_input"],
            "response": record["response"],
            "retrieved_contexts": (record["retrieved_contexts"]),
            "reference": record["reference"]
        })
    if not samples:
        raise ValueError("No eligible evaluation samples found.")
    dataset = EvaluationDataset.from_list(samples)
    return dataset, eligible_records


def run_evaluation(dataset):
    evaluator_llm, evaluator_embeddings = (build_evaluator())
    metrics = [
        Faithfulness(),
        ResponseRelevancy(),
        LLMContextPrecisionWithReference(),
        LLMContextRecall(),
        FactualCorrectness()
    ]
    run_config = RunConfig(timeout=120, max_retries=2, max_workers=2)
    return evaluate(dataset=dataset,
                    metrics=metrics,
                    llm=evaluator_llm,
                    embeddings=evaluator_embeddings,
                    run_config=run_config,
                    raise_exceptions=False,
                    show_progress=True)


def build_summary(records, results_df):
    total = len(records)
    successful = [record for record in records if not record.get("error")]
    correctly_routed = [record for record in successful if record.get("route") == "technical_qa"]
    guardrail_failures = [
        record for record in successful if record.get("output_validation", {}).get("status") == "failed"
    ]
    answered = [
        record for record in correctly_routed if record.get("evidence_status") in ("sufficient", "partial")
        and record.get("citation_count", 0) > 0 and record.get("output_validation", {}).get("status") != "failed"
    ]
    summary = {
        "total_questions": total,
        "successful_executions": len(successful),
        "evaluated_questions": len(results_df),
        "evaluation_coverage": (len(results_df) / total),
        "routing_accuracy": (len(correctly_routed) / total),
        "guardrail_rejections": len(guardrail_failures),
        "answer_coverage": (len(answered) / total),
        "average_latency_ms":
        (sum(record["latency_ms"] for record in successful) / len(successful) if successful else None)
    }
    metric_columns = [
        column for column in results_df.select_dtypes(include="number").columns
        if column not in ("latency_ms", "retry_count")
    ]
    summary["ragas_metrics"] = {}
    for column in metric_columns:
        values = results_df[column].dropna()
        summary["ragas_metrics"][column] = {
            "mean": (round(float(values.mean()), 4) if len(values) else None),
            "scored_samples": int(len(values)),
            "failed_scores": int(results_df[column].isna().sum())
        }
    return summary


def main():
    records = load_responses()
    dataset, eligible_records = prepare_dataset(records)
    print("Total questions:", len(records))
    print("Eligible questions:", len(eligible_records))
    result = run_evaluation(dataset)
    df = result.to_pandas()
    df.insert(0, "id", [record["id"] for record in eligible_records])
    df["technology"] = [record["technology"] for record in eligible_records]
    df["difficulty"] = [record["difficulty"] for record in eligible_records]
    df["latency_ms"] = [record["latency_ms"] for record in eligible_records]
    df["retry_count"] = [record["retry_count"] for record in eligible_records]
    df["guardrail_status"] = [record["output_validation"].get("status") for record in eligible_records]
    results_path = (EVALUATION_DIR / "ragas_results.csv")
    df.to_csv(results_path, index=False)
    summary = build_summary(records, df)
    summary_path = (EVALUATION_DIR / "ragas_summary.json")
    with open(summary_path, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2, allow_nan=False)
    print("\nEVALUATION SUMMARY")
    print(json.dumps(summary, indent=2))
    print("\nResults saved to:", results_path)
    print("Summary saved to:", summary_path)


if __name__ == "__main__":
    main()
