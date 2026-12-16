# TraceMind — AI-Powered Incident Investigation Copilot

TraceMind is an advanced RAG-based copilot designed to investigate application failures, analyze logs, identify potential root causes, and provide evidence-backed technical recommendations.

## Key Features

- **Hybrid Retrieval:** Dense vector search, BM25, Reciprocal Rank Fusion (RRF), metadata filtering, and optional cross-encoder reranking.
- **Adaptive RAG:** Intelligent routing between technical Q&A and incident investigation.
- **Corrective RAG:** Evidence evaluation, query rewriting, and bounded retrieval retries.
- **Agentic RAG:** Dynamic tool selection, log analysis, evidence correlation, and structured investigation reports.
- **Guardrails:** Input validation, prompt injection checks, citation validation, and semantic grounding.
- **Evaluation:** Retrieval benchmarking, RAGAS metrics, and agentic workflow evaluation.
- **Observability:** Request tracking, node-level latency monitoring, and error handling.

## Architecture

```mermaid
flowchart TD
    UI["Streamlit Frontend"] --> API["FastAPI Backend"]
    API --> IG["Input Guardrails"]
    IG --> R{"Adaptive Router"}

    R -->|Technical Q&A| H["Hybrid Retrieval"]
    R -->|Investigation| A["Investigation Agent"]
    R -->|Out of Scope| O["Reject Query"]

    H --> E{"Evidence Evaluation"}
    E -->|Retry Available| Q["Query Rewriting"]
    Q --> H
    E -->|Sufficient Evidence / Limit Reached| G["Grounded Answer / Abstention"]

    A --> T["Tool Execution"]
    T -->|Continue Investigation| A
    A -->|Finish| C["Evidence Correlation"]
    T -->|Budget Exhausted| C
    C --> IR["Structured Investigation Report"]

    G --> OG["Output Guardrails"]
    IR --> OG
    O --> RES["API Response"]
    OG --> RES

    H -.-> DB[("PostgreSQL + pgvector")]
    T -.-> DB

    R -.-> LLM["OpenAI API"]
    E -.-> LLM
    A -.-> LLM
    G -.-> LLM
    IR -.-> LLM
    Q -.-> LLM
    OG -.-> LLM
```



## Technology Stack

Python · LangChain · LangGraph · FastAPI · PostgreSQL · pgvector · Sentence Transformers · OpenAI · RAGAS · Streamlit · Docker

## Dataset

- 25 technical documentation sources
- 10 synthetic historical incidents
- 1,264 indexed chunks
- 5,050 synthetic application logs

## Retrieval Benchmark

Evaluated on 30 queries targeting synthetic historical incidents.

| Strategy | Recall@5 | MRR | Avg. Latency |
|---|---:|---:|---:|
| Dense | 93.33% | 0.8067 | 54.77 ms |
| BM25 | 90.00% | 0.8194 | 3.17 ms |
| Hybrid | 96.67% | 0.9167 | 59.36 ms |
| Hybrid + Reranking | 96.67% | 0.8889 | 1,149.84 ms |

Hybrid retrieval was selected as the default strategy based on its effectiveness and latency trade-off in this benchmark.

## Getting Started

Clone the repository:

```bash
git clone https://github.com/saleha-fatima/TraceMind.git
cd TraceMind
```

Configure environment variables:

```bash
cp .env.example .env
```

Add your OpenAI API key and database configuration.

Prepare the source dataset using the scripts in `scripts/`.

Build and start the services:

```bash
docker compose up --build -d
```

Initialize and populate the database:

```bash
docker compose exec postgres psql -U postgres -d tracemind -c "CREATE EXTENSION IF NOT EXISTS vector;"
docker compose exec backend python -m app.database.init_db
docker compose exec backend python -m app.ingestion.pipeline
```

- Frontend: http://localhost:8501
- API documentation: http://localhost:8000/docs

## Limitations & Future Work

The current version is a local proof of concept using a predefined knowledge base and synthetic incident data. Benchmark results are exploratory and do not represent production performance.

Future enhancements include dynamic log ingestion, automated web retrieval, live infrastructure integrations, and cloud deployment.