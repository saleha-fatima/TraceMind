
import logging

import psycopg
import openai

from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.guardrails.exceptions import InputGuardrailError


logger = logging.getLogger(__name__)


def error_response(request, status, code, message):

    request_id = getattr(
        request.state,
        "request_id",
        None
    )

    return JSONResponse(

        status_code=status,

        content={
            "request_id": request_id,

            "error": {
                "code": code,
                "message": message
            }
        },

        headers={
            "X-Request-ID": request_id or "unknown"
        }
    )


def register_exception_handlers(app):

    @app.exception_handler(InputGuardrailError)
    async def guardrail_error(request, error):

        return error_response(
            request,
            400,
            error.code,
            str(error)
        )


    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):

        return error_response(
            request,
            422,
            "INVALID_REQUEST",
            "Request validation failed."
        )


    @app.exception_handler(psycopg.Error)
    async def database_error(request, error):

        logger.error(
            "Database failure | request_id=%s | type=%s",
            request.state.request_id,
            type(error).__name__
        )

        return error_response(
            request,
            503,
            "DATABASE_ERROR",
            "Database operation failed."
        )


    @app.exception_handler(openai.RateLimitError)
    async def rate_limit_error(request, error):

        return error_response(
            request,
            503,
            "LLM_RATE_LIMIT",
            "AI service temporarily unavailable."
        )


    @app.exception_handler(openai.APITimeoutError)
    async def timeout_error(request, error):

        return error_response(
            request,
            504,
            "LLM_TIMEOUT",
            "AI service response timed out."
        )


    @app.exception_handler(openai.APIError)
    async def llm_error(request, error):

        logger.error(
            "LLM failure | request_id=%s | type=%s",
            request.state.request_id,
            type(error).__name__
        )

        return error_response(
            request,
            502,
            "LLM_ERROR",
            "AI service request failed."
        )


    @app.exception_handler(Exception)
    async def unexpected_error(request, error):

        logger.error(
            "Unexpected failure | request_id=%s | type=%s",
            getattr(request.state, "request_id", None),
            type(error).__name__
        )

        return error_response(
            request,
            500,
            "INTERNAL_ERROR",
            "An unexpected error occurred."
        )
