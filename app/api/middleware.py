
import time
import uuid
import logging

# Middleware is code that executes before and after an API request is processed.
logger = logging.getLogger(__name__)


async def request_tracking(request, call_next):

    request_id = str(uuid.uuid4())

    request.state.request_id = request_id

    start = time.perf_counter()

    logger.info(
        "Request started | id=%s | method=%s | path=%s",
        request_id,
        request.method,
        request.url.path
    )

    try:

        response = await call_next(request)

    except Exception:

        logger.error(
            "Request failed | id=%s | latency_ms=%.2f",

            request_id,

            (time.perf_counter() - start) * 1000
        )

        raise

    latency_ms = (
        time.perf_counter() - start
    ) * 1000

    response.headers["X-Request-ID"] = request_id

    logger.info(
        "Request completed | id=%s | "
        "status=%s | latency_ms=%.2f",

        request_id,

        response.status_code,

        latency_ms
    )

    return response
