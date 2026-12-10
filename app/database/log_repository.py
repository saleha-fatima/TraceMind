from app.database.connection import get_connection
from app.schemas.logs import LogSearchFilters


def build_log_query(filters: LogSearchFilters):
    conditions = []
    parameters = []
    # Exact-match filters
    exact_filters = {
        "service": filters.service,
        "level": filters.level,
        "request_id": filters.request_id,
        "error_code": filters.error_code
    }
    for column, value in exact_filters.items():
        if value is not None:
            conditions.append(f"{column} = %s")
            parameters.append(value)
    # Time-range filters
    if filters.start_time is not None:
        conditions.append("timestamp >= %s")
        parameters.append(filters.start_time)
    if filters.end_time is not None:
        conditions.append("timestamp <= %s")
        parameters.append(filters.end_time)
    # Case-insensitive literal keyword search
    if filters.keyword is not None:
        conditions.append("POSITION(LOWER(%s) IN LOWER(message)) > 0")
        parameters.append(filters.keyword)
    where_clause = ""
    if conditions:
        where_clause = ("WHERE " + " AND ".join(conditions))
    query = f"""
        SELECT
            log_id,
            timestamp,
            service,
            level,
            message,
            request_id,
            error_code,
            synthetic
        FROM application_logs
        {where_clause}
        ORDER BY timestamp DESC, log_id DESC
        LIMIT %s
    """
    parameters.append(filters.limit)
    return query, parameters


def search_application_logs(filters: LogSearchFilters):
    query, parameters = build_log_query(filters)
    with get_connection() as connection:
        connection.execute("SET TRANSACTION READ ONLY")
        connection.execute("SET LOCAL statement_timeout = '5s'")
        results = connection.execute(query, parameters).fetchall()
    # Convert timestamps into JSON-compatible strings
    for log in results:
        log["timestamp"] = (log["timestamp"].isoformat())
    return results
