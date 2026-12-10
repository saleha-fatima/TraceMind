import hashlib
import json
from pathlib import Path

from langchain_core.documents import Document

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"


def read_jsonl(path):
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def load_technical_documents():
    path = DATA_DIR / "documentation" / "documents.jsonl"
    records = read_jsonl(path)
    documents = []
    for record in records:
        document = Document(page_content=record["content"],
                            metadata={
                                "document_id": record["document_id"],
                                "title": record["title"],
                                "source": record["source"],
                                "source_type": "technical_documentation",
                                "url": record["url"],
                                "resolved_url": record["resolved_url"],
                                "content_hash": record["content_hash"],
                                "collected_at": record["collected_at"]
                            })
        documents.append(document)
    return documents


def load_historical_incidents():
    path = DATA_DIR / "incidents" / "incidents.jsonl"
    records = read_jsonl(path)
    documents = []
    for record in records:
        content = f"""
Title: {record['title']}
Technology: {record['technology']}
Service: {record['service']}
Severity: {record['severity']}
Symptoms:
{record['symptoms']}
Root Cause:
{record['root_cause']}
Resolution:
{record['resolution']}
Error Code:
{record['error_code']}
Error Message:
{record['error_message']}
Warning Message:
{record['warning_message']}
Tags:
{', '.join(record['tags'])}
""".strip()
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        document = Document(page_content=content,
                            metadata={
                                "document_id": record["incident_id"],
                                "title": record["title"],
                                "source": record["technology"],
                                "source_type": "historical_incident",
                                "url": None,
                                "service": record["service"],
                                "severity": record["severity"],
                                "error_code": record["error_code"],
                                "tags": record["tags"],
                                "synthetic": record["synthetic"],
                                "status": record["status"],
                                "content_hash": content_hash
                            })
        documents.append(document)
    return documents


def load_all_documents():
    technical_documents = load_technical_documents()
    historical_incidents = load_historical_incidents()
    return technical_documents + historical_incidents


def load_application_logs():
    path = DATA_DIR / "logs" / "application_logs.jsonl"
    return read_jsonl(path)
