import psycopg

from contextlib import contextmanager
from psycopg.rows import dict_row
from pgvector.psycopg import register_vector

from app.config import settings
"""This module will be reused throughout TraceMind for ingestion, vector retrieval, historical incident retrieval and SQL-based log investigation.

The context manager ensures connections are closed and transactions are committed or rolled back appropriately.

later add connection pooling when we prepare our API for concurrent requests. For now, this simpler implementation is sufficient."""

@contextmanager
def get_connection():

    with psycopg.connect(
        settings.DATABASE_URL,
        row_factory=dict_row
    ) as connection:

        register_vector(connection)

        yield connection