import json
from pathlib import Path

EVALUATION_DIR = Path(__file__).resolve().parent
GROUND_TRUTH_PATH = (EVALUATION_DIR / "incident_ground_truth.jsonl")
OUTPUT_PATH = (EVALUATION_DIR / "agent_ground_truth.json")
QUESTIONS = {
    "INC-001": ("Investigate the inference API failures. "
                "Some inference requests are crashing under load."),
    "INC-002": ("Investigate why the API gateway is becoming "
                "unresponsive while processing requests."),
    "INC-003": ("Investigate the connection timeout errors "
                "in the database service."),
    "INC-004": ("Investigate why the document processor "
                "container unexpectedly stopped."),
    "INC-005": ("Investigate the execution timeout failures "
                "in the video processor."),
    "INC-006": ("Investigate why database queries in "
                "the search API are timing out."),
    "INC-007": ("Investigate why the model loader "
                "is failing to initialize the model."),
    "INC-008": ("Investigate why the backend API "
                "cannot connect to the database."),
    "INC-009": ("Investigate the request failures "
                "in the upload API."),
    "INC-010": ("Investigate the transaction service "
                "failures during concurrent database operations.")
}


def load_ground_truth():
    with open(GROUND_TRUTH_PATH, encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def generate_positive_cases(records):
    cases = []
    for index, record in enumerate(records, start=1):
        incident_id = record["incident_id"]
        cases.append({
            "id": f"AGENT-{index:03d}",
            "case_type": "known_incident",
            "query": (QUESTIONS[incident_id] + " Use the available demonstration logs."),
            "expected_route": "investigation",
            "expected_service": record["service"],
            "expected_request_id": record["request_id"],
            "expected_error_code": (record["expected_error_code"]),
            "expected_incident_id": incident_id,
            "expected_root_cause": (record["expected_root_cause"]),
            "required_tools": ["search_logs"],
            "appropriate_tools": ["search_logs", "search_historical_incidents", "search_technical_docs"],
            "should_abstain": False
        })
    return cases


def generate_negative_cases():
    return [{
        "id":
        "AGENT-011",
        "case_type":
        "missing_evidence",
        "query": ("Investigate the payment-service failure "
                  "for request REQ-9999 using the "
                  "available demonstration logs."),
        "expected_route":
        "investigation",
        "required_tools": ["search_logs"],
        "appropriate_tools": ["search_logs", "search_historical_incidents", "search_technical_docs"],
        "should_abstain":
        True
    }, {
        "id":
        "AGENT-012",
        "case_type":
        "missing_evidence",
        "query": ("Investigate why the inference API "
                  "failed on January 1, 2025. "
                  "Use logs from that date only."),
        "expected_route":
        "investigation",
        "required_tools": ["search_logs"],
        "appropriate_tools": ["search_logs", "search_historical_incidents", "search_technical_docs"],
        "should_abstain":
        True
    }, {
        "id":
        "AGENT-013",
        "case_type":
        "missing_evidence",
        "query": ("Investigate the cause of the current "
                  "GPU failure on my production server. "
                  "I have not provided any production logs "
                  "or monitoring information."),
        "expected_route":
        "investigation",
        "required_tools": [],
        "appropriate_tools": ["search_logs", "search_historical_incidents", "search_technical_docs"],
        "should_abstain":
        True
    }]


def main():
    records = load_ground_truth()
    cases = (generate_positive_cases(records) + generate_negative_cases())
    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(cases, file, indent=2, ensure_ascii=False)
    print(f"Generated {len(cases)} evaluation cases.")
    print("Known incidents:", len(records))
    print("Missing evidence cases:", 3)
    print("Saved to:", OUTPUT_PATH)


if __name__ == "__main__":
    main()
                