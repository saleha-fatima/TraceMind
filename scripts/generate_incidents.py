
import json
from pathlib import Path

OUTPUT_DIR = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "incidents"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SCENARIOS = [
    {
        "title": "GPU out of memory during concurrent inference",
        "technology": "pytorch",
        "service": "inference-api",
        "severity": "critical",
        "symptoms": "Inference requests fail under concurrent load.",
        "root_cause": "Concurrent inference requests exhaust GPU memory.",
        "resolution": "Limit concurrency, introduce request queuing and reduce batch size.",
        "error_code": "GPU_OOM",
        "error_message": "CUDA out of memory. Tried to allocate 512 MiB.",
        "warning_message": "GPU memory utilization reached 96%.",
        "tags": ["cuda", "gpu", "memory", "concurrency"]
    },
    {
        "title": "FastAPI endpoint blocks concurrent requests",
        "technology": "fastapi",
        "service": "api-gateway",
        "severity": "high",
        "symptoms": "API latency increases significantly under load.",
        "root_cause": "Blocking synchronous operations inside an async endpoint block the event loop.",
        "resolution": "Use asynchronous I/O or offload blocking operations to an appropriate executor.",
        "error_code": "EVENT_LOOP_BLOCKED",
        "error_message": "Request deadline exceeded while event loop was blocked.",
        "warning_message": "Event loop lag exceeded 2000 milliseconds.",
        "tags": ["async", "latency", "concurrency"]
    },
    {
        "title": "Database connection pool exhausted",
        "technology": "postgresql",
        "service": "database-service",
        "severity": "critical",
        "symptoms": "Requests requiring database access fail intermittently.",
        "root_cause": "Database connections are not returned to the connection pool.",
        "resolution": "Use context managers, release connections reliably and monitor pool utilization.",
        "error_code": "DB_POOL_EXHAUSTED",
        "error_message": "Timeout waiting for an available database connection.",
        "warning_message": "Connection pool utilization reached 100%.",
        "tags": ["database", "connection", "pool"]
    },
    {
        "title": "Docker container terminated by OOM killer",
        "technology": "docker",
        "service": "document-processor",
        "severity": "critical",
        "symptoms": "Container unexpectedly stops during document processing.",
        "root_cause": "Container memory consumption exceeds its configured memory limit.",
        "resolution": "Optimize memory usage, process documents incrementally and review container memory limits.",
        "error_code": "CONTAINER_OOM",
        "error_message": "Container terminated with exit code 137; OOMKilled=true.",
        "warning_message": "Container memory usage approaching configured limit.",
        "tags": ["docker", "oom", "memory"]
    },
    {
        "title": "AWS Lambda function execution timeout",
        "technology": "aws_lambda",
        "service": "video-processor",
        "severity": "high",
        "symptoms": "Large video processing requests fail before completion.",
        "root_cause": "Video decoding workload exceeds the configured function timeout.",
        "resolution": "Optimize decoding, review memory and timeout settings, or migrate long-running workloads to suitable compute.",
        "error_code": "LAMBDA_TIMEOUT",
        "error_message": "Task timed out after 300.00 seconds.",
        "warning_message": "Video decoding duration approaching execution deadline.",
        "tags": ["lambda", "timeout", "video"]
    },
    {
        "title": "Slow database query due to missing index",
        "technology": "postgresql",
        "service": "search-api",
        "severity": "high",
        "symptoms": "Search endpoint latency increases as the dataset grows.",
        "root_cause": "Frequently filtered column lacks a suitable index.",
        "resolution": "Inspect EXPLAIN ANALYZE output and create an appropriate index.",
        "error_code": "SLOW_QUERY",
        "error_message": "Query execution exceeded statement timeout.",
        "warning_message": "Sequential scan detected on a large table.",
        "tags": ["index", "query", "performance"]
    },
    {
        "title": "Model initialization failure",
        "technology": "pytorch",
        "service": "model-loader",
        "severity": "critical",
        "symptoms": "Inference service fails during startup.",
        "root_cause": "Model checkpoint is incompatible with the initialized architecture.",
        "resolution": "Verify model architecture, checkpoint version and parameter dimensions.",
        "error_code": "MODEL_LOAD_FAILED",
        "error_message": "RuntimeError: size mismatch while loading state_dict.",
        "warning_message": "Checkpoint architecture metadata does not match configuration.",
        "tags": ["model", "checkpoint", "startup"]
    },
    {
        "title": "Docker service communication failure",
        "technology": "docker",
        "service": "backend-api",
        "severity": "high",
        "symptoms": "Backend cannot communicate with the database container.",
        "root_cause": "Application and database containers are attached to different networks.",
        "resolution": "Attach containers to a shared network and use the correct service hostname.",
        "error_code": "NETWORK_UNREACHABLE",
        "error_message": "Database hostname resolution failed.",
        "warning_message": "Database connectivity health check failed.",
        "tags": ["docker", "network", "dns"]
    },
    {
        "title": "API request validation failure",
        "technology": "fastapi",
        "service": "upload-api",
        "severity": "medium",
        "symptoms": "Client requests return HTTP 422 responses.",
        "root_cause": "Client payload does not match the expected Pydantic schema.",
        "resolution": "Validate request fields against the API schema and correct the client payload.",
        "error_code": "VALIDATION_ERROR",
        "error_message": "HTTP 422: Request body validation failed.",
        "warning_message": "Required request field is missing.",
        "tags": ["pydantic", "validation", "api"]
    },
    {
        "title": "PostgreSQL transaction deadlock",
        "technology": "postgresql",
        "service": "transaction-service",
        "severity": "high",
        "symptoms": "Concurrent database updates fail intermittently.",
        "root_cause": "Transactions acquire shared resources in inconsistent order.",
        "resolution": "Acquire locks in a consistent order, shorten transactions and implement bounded retries.",
        "error_code": "DB_DEADLOCK",
        "error_message": "SQLSTATE 40P01: deadlock detected.",
        "warning_message": "Transaction waiting for a conflicting lock.",
        "tags": ["database", "transaction", "locking"]
    }
]


def generate_incidents():

    incidents = []

    for index, scenario in enumerate(SCENARIOS, start=1):

        incident = {
            "incident_id": f"INC-{index:03d}",
            "source_type": "historical_incident",
            "synthetic": True,
            "status": "resolved",
            **scenario
        }

        incidents.append(incident)

    output_path = OUTPUT_DIR / "incidents.jsonl"

    with open(output_path, "w", encoding="utf-8") as file:
        for incident in incidents:
            file.write(json.dumps(incident) + "\n")

    print(f"Generated {len(incidents)} historical incidents.")
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    generate_incidents()
