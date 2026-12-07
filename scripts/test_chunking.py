
from collections import Counter

from app.ingestion.loaders import (
    load_all_documents,
    load_application_logs
)

from app.ingestion.chunker import chunk_all_documents


def main():

    documents = load_all_documents()
    logs = load_application_logs()

    chunks = chunk_all_documents(documents)

    print("\n--- Dataset Summary ---")

    print("Total documents:", len(documents))
    print("Total logs:", len(logs))
    print("Total chunks:", len(chunks))

    print("\nDocuments by source type:")

    print(Counter(
        doc.metadata["source_type"]
        for doc in documents
    ))

    print("\nChunks by source type:")

    print(Counter(
        chunk.metadata["source_type"]
        for chunk in chunks
    ))

    lengths = [
        len(chunk.page_content)
        for chunk in chunks
    ]

    print("\n--- Chunk Statistics ---")

    print("Minimum length:", min(lengths))
    print("Maximum length:", max(lengths))
    print("Average length:", round(
        sum(lengths) / len(lengths), 2
    ))

    print("\n--- Sample Technical Chunk ---")

    print(chunks[0].metadata)
    print(chunks[0].page_content)

    print("\n--- Sample Historical Incident ---")

    incident = next(
        chunk for chunk in chunks
        if chunk.metadata["source_type"]
        == "historical_incident"
    )

    print(incident.metadata)
    print(incident.page_content)

    # Basic validation
    chunk_ids = [
        chunk.metadata["chunk_id"]
        for chunk in chunks
    ]

    assert len(chunk_ids) == len(set(chunk_ids))

    assert all(
        chunk.page_content.strip()
        for chunk in chunks
    )

    print("\nBasic validation passed!")
    token_lengths = [
        chunk.metadata["token_count"]
        for chunk in chunks
    ]

    print("\n--- Token Statistics ---")

    print("Minimum tokens:", min(token_lengths))
    print("Maximum tokens:", max(token_lengths))

    print(
        "Average tokens:",
        round(sum(token_lengths) / len(token_lengths), 2)
    )

    print(
        "Chunks exceeding limit:",
        sum(
            length > 256
            for length in token_lengths
        )
    )

if __name__ == "__main__":
    main()
