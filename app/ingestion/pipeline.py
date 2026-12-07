"""5. Why do we need an ingestion signature?
Checking only the content hash isn't enough.

Imagine that tomorrow we change our chunk size from 200 tokens to 150 tokens. The original document content hasn't changed, but we still need to regenerate its chunks and embeddings."""
import json
import hashlib
import time

from app.config import settings
from app.database.connection import get_connection

from app.database.repository import (
    get_existing_documents,
    upsert_document,
    replace_document_chunks,
    upsert_application_logs
)

from app.ingestion.loaders import (
    load_all_documents,
    load_application_logs
)

from app.ingestion.chunker import chunk_document
from app.ingestion.embedder import generate_embeddings


def get_ingestion_signature():

    configuration = {
        "embedding_model": settings.EMBEDDING_MODEL,
        "embedding_dimension": settings.EMBEDDING_DIMENSION,
        "max_embedding_tokens": settings.MAX_EMBEDDING_TOKENS,
        "chunk_size": settings.CHUNK_SIZE,
        "chunk_overlap": settings.CHUNK_OVERLAP,
        "chunking_version": "v2", #Whenever we manually change the chunking algorithm, we'll also increment chunking_version.
        "normalize_embeddings": True
    }

    return hashlib.sha256(
        json.dumps(
            configuration,
            sort_keys=True
        ).encode("utf-8")
    ).hexdigest()


def needs_ingestion(
    document,
    existing_documents,
    signature
):

    document_id = document.metadata["document_id"]

    existing = existing_documents.get(document_id)

    if existing is None:
        return True

    content_changed = (
        existing["content_hash"]
        != document.metadata["content_hash"]
    )

    configuration_changed = (
        existing["metadata"].get("ingestion_signature")
        != signature
    )

    return content_changed or configuration_changed


def ingest_documents():

    documents = load_all_documents()

    signature = get_ingestion_signature()

    with get_connection() as connection:

        existing_documents = get_existing_documents(
            connection
        )

    stats = {
        "new_documents": 0,
        "updated_documents": 0,
        "skipped_documents": 0,
        "chunks_embedded": 0
    }

    for document in documents:

        document_id = document.metadata["document_id"]

        if not needs_ingestion(
            document,
            existing_documents,
            signature
        ):

            stats["skipped_documents"] += 1

            print(f"[SKIPPED] {document.metadata['title']}")

            continue

        chunks = chunk_document(document)

        if not chunks:
            raise ValueError(
                f"No chunks generated for {document_id}"
            )

        texts = [
            chunk.page_content
            for chunk in chunks
        ]

        embeddings = generate_embeddings(texts)

        # Atomic transaction for each document
        with get_connection() as connection:

            upsert_document(
                connection,
                document,
                signature
            )

            replace_document_chunks(
                connection,
                document_id,
                chunks,
                embeddings
            )

        if document_id in existing_documents:

            stats["updated_documents"] += 1

        else:

            stats["new_documents"] += 1

        stats["chunks_embedded"] += len(chunks)

        print(
            f"[INGESTED] {document.metadata['title']} "
            f"| Chunks: {len(chunks)}"
        )

    return stats


def ingest_logs():

    logs = load_application_logs()

    with get_connection() as connection:

        upsert_application_logs(connection, logs)

    return len(logs)


def run_ingestion():

    start_time = time.perf_counter()

    document_stats = ingest_documents()

    log_count = ingest_logs()

    elapsed_time = time.perf_counter() - start_time

    print("\n--- Ingestion Summary ---")

    for key, value in document_stats.items():

        print(f"{key}: {value}")

    print(f"Logs processed: {log_count}")

    print(f"Total time: {elapsed_time:.2f} seconds")


if __name__ == "__main__":
    run_ingestion()
