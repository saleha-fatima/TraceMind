from datetime import datetime

from langchain_core.tools import tool

from app.database.log_repository import search_application_logs
from app.schemas.logs import LogSearchFilters


@tool(args_schema=LogSearchFilters)
def search_logs(service: str | None = None,
                level: str | None = None,
                request_id: str | None = None,
                error_code: str | None = None,
                start_time: datetime | None = None,
                end_time: datetime | None = None,
                keyword: str | None = None,
                limit: int = 20) -> dict:
    """
    Search application logs for errors, warnings,
    request traces and related events.

    Use this tool to investigate reported incidents,
    identify error codes and correlate events using
    service names, timestamps and request IDs.

    Results are ordered from newest to oldest.
    All supplied filters are combined using AND.
    """
    filters = LogSearchFilters(service=service,
                               level=level,
                               request_id=request_id,
                               error_code=error_code,
                               start_time=start_time,
                               end_time=end_time,
                               keyword=keyword,
                               limit=limit)
    logs = search_application_logs(filters)
    return {"source_type": "application_logs", "count": len(logs), "logs": logs}
