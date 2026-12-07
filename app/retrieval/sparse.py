
import re
import numpy as np

from functools import lru_cache
from rank_bm25 import BM25Okapi

from app.config import settings
from app.database.connection import get_connection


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
                d.url

            FROM chunks c

            JOIN documents d
                ON c.document_id = d.document_id

            ORDER BY c.chunk_id
            """
        ).fetchall()

    if not documents:
        return None, []

    tokenized_corpus = [
        tokenize(document["content"])
        for document in documents
    ]

    bm25 = BM25Okapi(
        tokenized_corpus,
        k1=1.5,
        b=0.75
    )

    print(
        f"BM25 index initialized with "
        f"{len(documents)} chunks"
    )

    return bm25, documents


def sparse_retrieval(query, top_k=None):

    if top_k is None:
        top_k = settings.SPARSE_TOP_K

    if top_k <= 0:
        raise ValueError("top_k must be positive")

    tokenized_query = tokenize(query)

    if not tokenized_query:
        return []

    bm25, documents = get_bm25_index()

    if bm25 is None:
        return []

    scores = bm25.get_scores(tokenized_query)

    ranked_indices = np.argsort(-scores)

    results = []

    for index in ranked_indices:

        score = float(scores[index])

        if score <= 0:
            continue

        results.append({
            **documents[index],
            "bm25_score": score
        })

        if len(results) >= top_k:
            break

    return results

# suppose we ingest a new document while our application is running. PostgreSQL will contain the new document, but our cached BM25 index won't.
def refresh_bm25_index():

    get_bm25_index.cache_clear()

    get_bm25_index()
