
import time
import logging

from fastapi import APIRouter, Request, HTTPException

from app.config import settings
from app.database.connection import get_connection
from app.schemas.api import QueryRequest, QueryResponse
from app.workflows.graph import run_workflow


logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "TraceMind"
    }

@router.get("/ready")
def readiness_check():
    try:
        with get_connection() as connection:
            connection.execute("SELECT 1")
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable."
        )
    if not settings.OPENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="LLM configuration unavailable."
        )
    return {
        "status": "ready",
        "database": "connected",
        "llm_configured": True
    }

@router.post("/api/v1/query",response_model=QueryResponse)
def execute_query(
    payload: QueryRequest,
    request: Request
):
    start = time.perf_counter()
    filters = (
        payload.filters.model_dump(
            exclude_none=True
        )
        if payload.filters
        else None
    )
    result = run_workflow(
        query=payload.query,
        filters=filters
    )
    latency_ms = round(
        (time.perf_counter() - start) * 1000,
        2
    )
    statistics = {}
    if result["route"] == "technical_qa":
        statistics = {
            "retry_count": result.get(
                "retry_count", 0
            ),
            "retrieval_attempts": len(
                result.get("retrieval_history", [])
            ),
            "retrieval": result.get(
                "retrieval_statistics", {}
            )
        }

    elif result["route"] == "investigation":
        statistics = result.get(
            "investigation_statistics", {}
        )
    logger.info(
        "Workflow completed | request_id=%s | "
        "route=%s | latency_ms=%.2f | validation=%s",
        request.state.request_id,
        result["route"],
        latency_ms,
        result.get(
            "output_validation", {}
        ).get("status")
    )

    return QueryResponse(
        request_id=request.state.request_id,
        route=result["route"],
        answer=result["answer"],
        evidence_status=result.get(
            "evidence_status"
        ),
        citations=result.get("citations", []),
        investigation_report=result.get(
            "investigation_report"
        ),
        statistics=statistics,
        output_validation=result.get(
            "output_validation", {}
        ),
        latency_ms=latency_ms
    )
