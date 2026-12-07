"""This module will be responsible for interacting with the database. Our ingestion pipeline shouldn't need to contain SQL queries directly."""


from psycopg.types.json import Jsonb


def get_existing_documents(connection):

    rows = connection.execute(
        """
        SELECT document_id, content_hash, metadata
        FROM documents
        """
    ).fetchall()

    return {
        row["document_id"]: row
        for row in rows
    }


def upsert_document(
    connection,
    document,
    ingestion_signature
):

    metadata = {
        **document.metadata,
        "ingestion_signature": ingestion_signature
    }

    connection.execute(
        """
        INSERT INTO documents (
            document_id,
            title,
            source_type,
            source,
            url,
            content,
            content_hash,
            metadata
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)

        ON CONFLICT (document_id)
        DO UPDATE SET
            title = EXCLUDED.title,
            source_type = EXCLUDED.source_type,
            source = EXCLUDED.source,
            url = EXCLUDED.url,
            content = EXCLUDED.content,
            content_hash = EXCLUDED.content_hash,
            metadata = EXCLUDED.metadata,
            updated_at = NOW()
        """,
        (
            metadata["document_id"],
            metadata["title"],
            metadata["source_type"],
            metadata["source"],
            metadata.get("url"),
            document.page_content,
            metadata["content_hash"],
            Jsonb(metadata)
        )
    )


def replace_document_chunks(
    connection,
    document_id,
    chunks,
    embeddings
):

    if len(chunks) != len(embeddings):
        raise ValueError("Chunk and embedding count mismatch")

    # Remove outdated chunks
    connection.execute(
        """
        DELETE FROM chunks
        WHERE document_id = %s
        """,
        (document_id,)
    )

    records = [
        (
            chunk.metadata["chunk_id"],
            document_id,
            chunk.metadata["chunk_index"],
            chunk.page_content,
            embedding
        )
        for chunk, embedding in zip(
            chunks, embeddings
        )
    ]

    with connection.cursor() as cursor:

        cursor.executemany(
            """
            INSERT INTO chunks (
                chunk_id,
                document_id,
                chunk_index,
                content,
                embedding
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            records
        )


def upsert_application_logs(connection, logs):

    records = [
        (
            log["log_id"],
            log["timestamp"],
            log["service"],
            log["level"],
            log["message"],
            log.get("request_id"),
            log.get("error_code"),
            log.get("synthetic", False)
        )
        for log in logs
    ]

    with connection.cursor() as cursor:

        cursor.executemany(
            """
            INSERT INTO application_logs (
                log_id,
                timestamp,
                service,
                level,
                message,
                request_id,
                error_code,
                synthetic
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)

            ON CONFLICT (log_id)
            DO UPDATE SET
                timestamp = EXCLUDED.timestamp,
                service = EXCLUDED.service,
                level = EXCLUDED.level,
                message = EXCLUDED.message,
                request_id = EXCLUDED.request_id,
                error_code = EXCLUDED.error_code,
                synthetic = EXCLUDED.synthetic
            """,
            records
        )
