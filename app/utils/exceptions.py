"""Application-specific exceptions and their HTTP handlers.

Keeping domain/HTTP errors in one place lets the service layer raise
meaningful exceptions (``NotFoundError``, ``ConflictError``, ...) without
importing FastAPI, and guarantees every error response shares the same JSON
shape: ``{"detail": "<message>"}``.
"""

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppException(Exception):
    """Base class for all expected application errors."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    default_message: str = "Application error"

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


class BadRequestError(AppException):
    """400 - the request is syntactically valid but violates a business rule."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_message = "Bad request"


class UnauthorizedError(AppException):
    """401 - authentication is missing or invalid."""

    status_code = status.HTTP_401_UNAUTHORIZED
    default_message = "Not authenticated"


class ForbiddenError(AppException):
    """403 - the authenticated user is not allowed to perform the action."""

    status_code = status.HTTP_403_FORBIDDEN
    default_message = "Operation not permitted"


class NotFoundError(AppException):
    """404 - the requested resource does not exist."""

    status_code = status.HTTP_404_NOT_FOUND
    default_message = "Resource not found"


class ConflictError(AppException):
    """409 - the request conflicts with the current state (e.g. duplicate email)."""

    status_code = status.HTTP_409_CONFLICT
    default_message = "Resource conflict"


def _error_response(status_code: int, detail: object) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None
    return JSONResponse(status_code=status_code, content={"detail": detail}, headers=headers)


def register_exception_handlers(app: FastAPI) -> None:
    """Attach handlers so all errors share a consistent response format."""

    @app.exception_handler(AppException)
    async def _handle_app_exception(_: Request, exc: AppException) -> JSONResponse:
        return _error_response(exc.status_code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        # FastAPI/pydantic already returns 422; we just normalise the body.
        # ``jsonable_encoder`` makes the error list JSON-safe (a validator that
        # raises ValueError puts that exception object in the ``ctx`` field).
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_ENTITY, jsonable_encoder(exc.errors())
        )
