
import json
import random
from pathlib import Path
from datetime import datetime, timedelta, timezone

ROOT_DIR = Path(__file__).resolve().parents[1]

INCIDENTS_PATH = (
    ROOT_DIR / "data" / "incidents" / "incidents.jsonl"
)

OUTPUT_DIR = ROOT_DIR / "data" / "logs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)

NORMAL_MESSAGES = [
    "Request received.",
    "Request completed successfully.",
    "Health check passed.",
    "Service is running normally.",
    "Background task completed.",
    "Configuration loaded successfully."
]


def create_log(timestamp, service, level, message,
               request_id=None, error_code=None):

    return {
        "timestamp": timestamp.isoformat(),
        "service": service,
        "level": level,
        "message": message,
        "request_id": request_id,
        "error_code": error_code,
        "synthetic": True
    }


def generate_logs():

    with open(INCIDENTS_PATH, encoding="utf-8") as file:
        incidents = [json.loads(line) for line in file]

    logs = []
    ground_truth = []

    start_time = datetime(
        2026, 12, 1, 8, 0, 0,
        tzinfo=timezone.utc
    )

    services = [incident["service"] for incident in incidents]

    for index, incident in enumerate(incidents):

        incident_time = start_time + timedelta(hours=index)

        service = incident["service"]

        request_id = f"REQ-{index + 1:04d}"

        # Normal application activity before the failure
        for _ in range(400):

            timestamp = incident_time - timedelta(
                seconds=random.randint(1, 1800)
            )

            logs.append(
                create_log(
                    timestamp=timestamp,
                    service=random.choice(services),
                    level="INFO",
                    message=random.choice(NORMAL_MESSAGES)
                )
            )

        # Warning preceding the failure
        logs.append(
            create_log(
                timestamp=incident_time - timedelta(seconds=10),
                service=service,
                level="WARNING",
                message=incident["warning_message"],
                request_id=request_id
            )
        )

        # Actual error
        logs.append(
            create_log(
                timestamp=incident_time,
                service=service,
                level="ERROR",
                message=incident["error_message"],
                request_id=request_id,
                error_code=incident["error_code"]
            )
        )

        # Subsequent failure activity
        for seconds in [2, 5, 10]:

            logs.append(
                create_log(
                    timestamp=incident_time + timedelta(seconds=seconds),
                    service=service,
                    level="ERROR",
                    message="Operation failed; investigation required.",
                    request_id=request_id
                )
            )

        # Normal activity from other services
        other_services = [
            name for name in services if name != service
        ]

        for _ in range(100):

            timestamp = incident_time + timedelta(
                seconds=random.randint(1, 1800)
            )

            logs.append(
                create_log(
                    timestamp=timestamp,
                    service=random.choice(other_services),
                    level="INFO",
                    message=random.choice(NORMAL_MESSAGES)
                )
            )

        # Keep expected investigation results separately
        ground_truth.append({
            "request_id": request_id,
            "incident_id": incident["incident_id"],
            "service": service,
            "incident_time": incident_time.isoformat(),
            "expected_error_code": incident["error_code"],
            "expected_root_cause": incident["root_cause"]
        })

    # Preserve chronological order
    logs.sort(key=lambda log: log["timestamp"])

    output_path = OUTPUT_DIR / "application_logs.jsonl"

    with open(output_path, "w", encoding="utf-8") as file:
        for index, log in enumerate(logs, start=1):
            log["log_id"] = f"LOG-{index:06d}"
            file.write(json.dumps(log) + "\n")

    evaluation_dir = ROOT_DIR / "evaluation"
    evaluation_dir.mkdir(exist_ok=True)

    with open(
        evaluation_dir / "incident_ground_truth.jsonl",
        "w",
        encoding="utf-8"
    ) as file:
        for record in ground_truth:
            file.write(json.dumps(record) + "\n")

    print(f"Generated {len(logs)} application logs.")
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    generate_logs()
