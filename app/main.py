"""SupportDesk FastAPI application factory and entrypoint.

Run locally with:
    uvicorn app.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.utils.exceptions import register_exception_handlers

DESCRIPTION = """
**SupportDesk** is a role-based support ticket management system.

Three roles are supported:

* **CUSTOMER** - raise tickets, track progress, reply in the conversation.
* **AGENT** - work on tickets assigned to them and update their status.
* **ADMIN** - manage users, assign tickets and monitor the operation.

Authenticate via `POST /api/v1/auth/login`, then click **Authorize** and paste
the returned `access_token` to try the protected endpoints.
"""


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description=DESCRIPTION,
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @app.get("/health", tags=["Health"], summary="Liveness probe")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": settings.VERSION}

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {"message": f"{settings.PROJECT_NAME} API", "docs": "/docs"}

    return app


app = create_app()
