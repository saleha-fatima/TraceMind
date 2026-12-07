
from app.database.connection import get_connection
from app.ingestion.embedder import embed_query
# However, pgvector requires ordering directly by the distance operator in ascending order for HNSW index usage.

from app.config import settings
from app.database.connection import get_connection
from app.ingestion.embedder import embed_query


def dense_retrieval(query, top_k=None):

    if top_k is None:
        top_k = settings.DENSE_TOP_K

    if top_k <= 0:
        raise ValueError("top_k must be positive")

    query_embedding = embed_query(query)

    with get_connection() as connection:

        connection.execute(
            "SELECT set_config('hnsw.ef_search', %s, true)",
            (str(settings.HNSW_EF_SEARCH),)
        )

        results = connection.execute(
            """
            SELECT
                c.chunk_id,
                c.document_id,
                c.content,
                d.title,
                d.source,
                d.source_type,
                d.url,
                1 - (c.embedding <=> %s) AS similarity

            FROM chunks c

            JOIN documents d
                ON c.document_id = d.document_id

            ORDER BY c.embedding <=> %s ASC

            LIMIT %s
            """,
            (
                query_embedding,
                query_embedding,
                top_k
            )
        ).fetchall()

    return results

# def dense_retrieval(query, top_k=5):
#
#     query_embedding = embed_query(query)
#
#     with get_connection() as connection:
#         # <=> calculates cosine distance in pgvector
#         results = connection.execute(
#             """
#             SELECT
#                 c.chunk_id,
#                 c.document_id,
#                 c.content,
#                 d.title,
#                 d.source,
#                 d.source_type,
#                 d.url,
#                 1 - (c.embedding <=> %s) AS similarity
#             FROM chunks c
#             JOIN documents d
#                 ON c.document_id = d.document_id
#             ORDER BY similarity DESC
#             LIMIT %s
#             """,
#             (query_embedding, top_k)
#         ).fetchall()
#
#     return results
