from __future__ import annotations

from collections import defaultdict
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import logger


class AppError(Exception):
    def __init__(self, status_code: int, message: str, expose: bool = True) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.expose = expose


class BadRequestError(AppError):
    def __init__(self, message: str = "Bad request") -> None:
        super().__init__(400, message)


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(401, message)


class ForbiddenError(AppError):
    def __init__(self, message: str = "Forbidden") -> None:
        super().__init__(403, message)


class NotFoundError(AppError):
    def __init__(self, message: str = "Not found") -> None:
        super().__init__(404, message)


class ConflictError(AppError):
    def __init__(self, message: str = "Conflict") -> None:
        super().__init__(409, message)


class TooManyRequestsError(AppError):
    def __init__(self, message: str = "Too many requests. Please try again later.") -> None:
        super().__init__(429, message)


def request_id_from(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


def error_response(
    request: Request,
    status_code: int,
    message: str,
    details: Any | None = None,
) -> JSONResponse:
    request_id = request_id_from(request)
    body: dict[str, Any] = {"message": message}
    if request_id:
        body["requestId"] = request_id
    if details is not None:
        body["details"] = details

    headers = {"X-Request-ID": request_id} if request_id else None
    return JSONResponse(status_code=status_code, content=body, headers=headers)


def _clean_validation_message(message: str) -> str:
    return message.removeprefix("Value error, ")


def _validation_details(exc: RequestValidationError) -> dict[str, list[str]]:
    details: dict[str, list[str]] = defaultdict(list)

    for error in exc.errors():
        loc = [part for part in error.get("loc", ()) if part not in {"body", "query", "path"}]
        field = ".".join(str(part) for part in loc) or "request"
        details[field].append(_clean_validation_message(str(error.get("msg", "Invalid value"))))

    return dict(details)


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    status_code = exc.status_code
    message = exc.message if exc.expose else "Internal server error"
    log_method = logger.error if status_code >= 500 else logger.warning
    log_method(
        "request failed",
        extra={
            "requestId": request_id_from(request),
            "method": request.method,
            "path": request.url.path,
            "statusCode": status_code,
        },
    )
    return error_response(request, status_code, message)


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return error_response(request, 400, "Invalid request", _validation_details(exc))


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse | Response:
    if exc.status_code == 404:
        return error_response(request, 404, f"Not Found - {request.url.path}")

    message = exc.detail if isinstance(exc.detail, str) else "Request failed"
    return error_response(request, exc.status_code, message)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception(
        "unhandled request failure",
        extra={
            "requestId": request_id_from(request),
            "method": request.method,
            "path": request.url.path,
        },
    )
    return error_response(request, 500, "Internal server error")


def install_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
