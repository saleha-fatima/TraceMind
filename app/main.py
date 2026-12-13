
from fastapi import FastAPI
from app.api.routes import router
from app.api.middleware import request_tracking

from app.api.error_handlers import (
    register_exception_handlers
)

from app.logging_config import configure_logging
configure_logging()

app = FastAPI(
    title="TraceMind",
    description=(
        "AI-powered incident investigation copilot "
        "with advanced and agentic RAG."
    ),
    version="1.0.0"
)


app.middleware("http")(request_tracking)
register_exception_handlers(app)
app.include_router(router)
