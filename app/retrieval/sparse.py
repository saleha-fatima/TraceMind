
import re
import numpy as np

from functools import lru_cache
from rank_bm25 import BM25Okapi

from app.config import settings
from app.database.connection import get_connection
from app.retrieval.filters import matches_filters
from app.schemas.retrieval import RetrievalFilters


def tokenize(text):

    return re.findall(
        r"[a-zA-Z0-9_]+",
        text.lower()
    )


@lru_cache(maxsize=1)
def get_bm25_index():

    with get_connection() as connection:

        documents = connection.execute(
            """
            SELECT
                c.chunk_id,
                c.document_id,
                c.content,
                d.title,
                d.source,
                d.source_type,
                d.url,
                d.metadata

            FROM chunks c

            JOIN documents d
                ON c.document_id = d.document_id

            ORDER BY c.chunk_id
            """
        ).fetchall()

    if not documents:
        return None, [], []

    tokenized_corpus = [
        tokenize(document["content"])
        for document in documents
    ]

    bm25 = BM25Okapi(
        tokenized_corpus,
        k1=1.5,
        b=0.75
    )

    token_sets = [
        set(tokens)
        for tokens in tokenized_corpus
    ]

    print(
        f"BM25 index initialized with "
        f"{len(documents)} chunks"
    )

    return bm25, documents, token_sets


def sparse_retrieval(
    query,
    top_k=None,
    filters: RetrievalFilters | None = None
):

    if top_k is None:
        top_k = settings.SPARSE_TOP_K

    if top_k <= 0:
        raise ValueError("top_k must be positive")

    tokenized_query = tokenize(query)

    if not tokenized_query:
        return []

    bm25, documents, token_sets = get_bm25_index()

    if bm25 is None:
        return []

    query_tokens = set(tokenized_query)

    eligible_indices = [
        index
        for index, document in enumerate(documents)

        if matches_filters(document, filters)
        and query_tokens.intersection(
            token_sets[index]
        )
    ]

    if not eligible_indices:
        return []

    scores = bm25.get_batch_scores(
        tokenized_query,
        eligible_indices
    )

    ranked_positions = np.argsort(
        -np.asarray(scores),
        kind="stable"
    )

    results = []

    for position in ranked_positions[:top_k]:

        index = eligible_indices[position]

        results.append({
            **documents[index],
            "bm25_score": float(scores[position])
        })

    return results


# suppose we ingest a new document while our application is running. PostgreSQL will contain the new document, but our cached BM25 index won't.
def refresh_bm25_index():

    get_bm25_index.cache_clear()

    get_bm25_index()
