# we have only one labeled relevant document per query the doc_id mentioned in jsonl is basically the relevant chunk, but we're retrieving five results.
import json
import time
import pandas as pd

from pathlib import Path

from app.retrieval.dense import dense_retrieval
from app.retrieval.sparse import sparse_retrieval
from app.retrieval.hybrid import hybrid_retrieval

from app.ingestion.embedder import get_embedding_model
from app.retrieval.sparse import get_bm25_index
from app.retrieval.ce_reranker import get_reranker_model

from evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank
)


K = 5

EVALUATION_DIR = Path(__file__).resolve().parent


def run_retrieval(query, strategy):

    start = time.perf_counter()

    if strategy == "dense":

        results = dense_retrieval(
            query,
            top_k=K
        )

    elif strategy == "sparse":

        results = sparse_retrieval(
            query,
            top_k=K
        )

    elif strategy == "hybrid":

        results = hybrid_retrieval(
            query,
            top_k=K,
            use_reranking=False
        )["results"]

    elif strategy == "advanced_hybrid":

        results = hybrid_retrieval(
            query,
            top_k=K,
            use_reranking=True
        )["results"]

    else:
        raise ValueError("Unknown strategy")

    latency_ms = (
        time.perf_counter() - start
    ) * 1000

    return results, latency_ms


def warmup():

    print("Initializing models and indexes...")

    get_embedding_model()
    get_bm25_index()
    get_reranker_model()

    for strategy in [
        "dense",
        "sparse",
        "hybrid",
        "advanced_hybrid"
    ]:

        run_retrieval(
            "API connection timeout",
            strategy
        )

    print("Warmup completed.")


def main():

    with open(
        EVALUATION_DIR / "retrieval_ground_truth.json"
    ) as file:

        dataset = json.load(file)

    strategies = [
        "dense",
        "sparse",
        "hybrid",
        "advanced_hybrid"
    ]

    warmup()

    records = []

    query_number = 0

    for sample in dataset:

        relevant = [sample["document_id"]]

        for query_type, query in sample["queries"].items():

            query_number += 1

            print(
                f"\nQuery {query_number}: {query}"
            )

            # Rotate execution order to reduce order bias
            offset = (query_number - 1) % len(strategies)

            execution_order = (
                strategies[offset:]
                + strategies[:offset]
            )

            for strategy in execution_order:

                results, latency = run_retrieval(
                    query,
                    strategy
                )

                retrieved = [
                    result["document_id"]
                    for result in results
                ]

                record = {
                    "query": query,
                    "query_type": query_type,
                    "strategy": strategy,
                    "expected_document": relevant[0],
                    "retrieved_documents": retrieved,
                    "precision_at_5": precision_at_k(
                        retrieved, relevant, K
                    ),
                    "recall_at_5": recall_at_k(
                        retrieved, relevant, K
                    ),
                    "reciprocal_rank": reciprocal_rank(
                        retrieved, relevant
                    ),
                    "latency_ms": latency
                }

                records.append(record)

                print(
                    f"{strategy:18s} | "
                    f"Recall: {record['recall_at_5']:.2f} | "
                    f"RR: {record['reciprocal_rank']:.2f} | "
                    f"Latency: {latency:.2f} ms"
                )

    df = pd.DataFrame(records)

    summary = df.groupby("strategy").agg(
        precision_at_5=("precision_at_5", "mean"),
        recall_at_5=("recall_at_5", "mean"),
        mrr=("reciprocal_rank", "mean"),
        avg_latency_ms=("latency_ms", "mean"),
        p95_latency_ms=(
            "latency_ms",
            lambda values: values.quantile(0.95)
        )
    )

    query_type_summary = df.groupby(
        ["query_type", "strategy"]
    ).agg(
        recall_at_5=("recall_at_5", "mean"),
        mrr=("reciprocal_rank", "mean"),
        avg_latency_ms=("latency_ms", "mean")
    )

    print("\n" + "=" * 80)
    print("OVERALL BENCHMARK RESULTS")
    print("=" * 80)

    print(summary.round(4).to_string())

    print("\n" + "=" * 80)
    print("PER QUERY TYPE RESULTS")
    print("=" * 80)

    print(query_type_summary.round(4).to_string())

    df.to_csv(
        EVALUATION_DIR / "retrieval_results.csv",
        index=False
    )

    summary.to_csv(
        EVALUATION_DIR / "retrieval_summary.csv"
    )

    query_type_summary.to_csv(
        EVALUATION_DIR / "query_type_summary.csv"
    )

    print("\nBenchmark results saved successfully.")


if __name__ == "__main__":
    main()
