# pgvector requires ordering directly by the distance operator in ascending order for HNSW index usage.
# HNSW is approximate, and pgvector may apply filters after scanning ANN candidates internally. Therefore, restrictive filters can sometimes return fewer than top_k results
from app.config import settings
from app.database.connection import get_connection
from app.ingestion.embedder import embed_query
from app.retrieval.filters import build_sql_filters
from app.schemas.retrieval import RetrievalFilters


def dense_retrieval(
    query,
    top_k=None,
    filters: RetrievalFilters | None = None
):

    if top_k is None:
        top_k = settings.DENSE_TOP_K

    if top_k <= 0:
        raise ValueError("top_k must be positive")

    if not query.strip():
        return []

    query_embedding = embed_query(query)

    where_clause, filter_parameters = (
        build_sql_filters(filters)
    )

    sql = f"""
        SELECT
            c.chunk_id,
            c.document_id,
            c.content,
            d.title,
            d.source,
            d.source_type,
            d.url,
            d.metadata,

            1 - (c.embedding <=> %s) AS similarity

        FROM chunks c

        JOIN documents d
            ON c.document_id = d.document_id

        {where_clause}

        ORDER BY c.embedding <=> %s ASC

        LIMIT %s
    """

    parameters = [
        query_embedding,
        *filter_parameters,
        query_embedding,
        top_k
    ]

    with get_connection() as connection:

        connection.execute(
            """
            SELECT set_config(
                'hnsw.ef_search',
                %s,
                true
            )
            """,
            (str(settings.HNSW_EF_SEARCH),)
        )

        results = connection.execute(
            sql,
            parameters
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
