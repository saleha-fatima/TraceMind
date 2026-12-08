
from app.schemas.retrieval import RetrievalFilters


COLUMN_FIELDS = {
    "source": "d.source",
    "source_type": "d.source_type",
    "document_id": "d.document_id"
}

METADATA_FIELDS = {
    "service",
    "severity",
    "error_code"
}
# two functions because dense retrieval operates inside PostgreSQL, whereas BM25 operates in Python memory.

def build_sql_filters(
    filters: RetrievalFilters | None
):

    if filters is None:
        return "", []

    conditions = []
    parameters = []

    values = filters.model_dump(exclude_none=True)

    for field, value in values.items():

        if field in COLUMN_FIELDS:

            conditions.append(
                f"{COLUMN_FIELDS[field]} = %s"
            )

            parameters.append(value)

        elif field in METADATA_FIELDS:

            conditions.append(
                "d.metadata ->> %s = %s"
            )

            parameters.extend([field, value])

    if not conditions:
        return "", []

    where_clause = "WHERE " + " AND ".join(
        conditions
    )

    return where_clause, parameters


def matches_filters(
    document,
    filters: RetrievalFilters | None
):

    if filters is None:
        return True

    values = filters.model_dump(exclude_none=True)

    metadata = document.get("metadata") or {}

    for field, expected_value in values.items():

        if field in COLUMN_FIELDS:
            actual_value = document.get(field)

        else:
            actual_value = metadata.get(field)

        if actual_value != expected_value:
            return False

    return True
