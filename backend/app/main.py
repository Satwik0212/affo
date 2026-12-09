"""FastAPI application entrypoint, middleware, and exception handlers."""

import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.router import api_router
from app.core.config import get_settings
from app.core.csrf import verify_csrf_origin
from app.core.errors import DomainError
from app.core.headers import SecurityHeadersMiddleware
from app.core.logging import configure_logging, redact_sensitive_text
from app.core.request_context import (
    generate_request_id,
    get_request_id,
    reset_request_id,
    set_request_id,
)
from app.db.session import dispose_engine
from app.schemas.common import ApiErrorDetail, ApiErrorField, ApiErrorResponse

logger = logging.getLogger(__name__)

_HTTP_STATUS_CODES: dict[int, str] = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "validation_error",
    429: "rate_limit_exceeded",
}


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Configure logging on startup and dispose database engine on shutdown."""
    settings = get_settings()
    configure_logging(settings.log_level)
    yield
    dispose_engine()


def _error_response(
    status_code: int,
    code: str,
    message: str,
    fields: list[ApiErrorField] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Build a standardized JSON error response with active request_id."""
    payload = ApiErrorResponse(
        error=ApiErrorDetail(
            code=code,
            message=message,
            request_id=get_request_id(),
            fields=fields,
        )
    )
    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(exclude_none=True),
        headers=headers,
    )


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        lifespan=lifespan,
        **settings.fastapi_docs_kwargs,
    )

    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def attach_request_id_and_csrf(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = request.headers.get("X-Request-Id") or generate_request_id()
        token = set_request_id(request_id)
        try:
            try:
                verify_csrf_origin(
                    request,
                    get_settings(),
                    allow_testclient_without_origin=True,
                )
            except DomainError as exc:
                response = _error_response(
                    status_code=exc.status_code,
                    code=exc.code,
                    message=exc.message,
                )
            else:
                try:
                    response = await call_next(request)
                except Exception as exc:
                    logger.error(
                        "Unhandled exception on %s %s: %s",
                        request.method,
                        request.url.path,
                        redact_sensitive_text(repr(exc)),
                    )
                    response = _error_response(
                        status_code=500,
                        code="internal_error",
                        message="An unexpected error occurred.",
                    )
        finally:
            reset_request_id(token)
        response.headers["X-Request-Id"] = request_id
        return response

    @application.exception_handler(DomainError)
    async def handle_domain_error(_: Request, exc: DomainError) -> JSONResponse:
        fields = [ApiErrorField(**item) for item in exc.fields] if exc.fields else None
        return _error_response(
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            fields=fields,
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        fields = [
            ApiErrorField(
                field=".".join(str(part) for part in err.get("loc", ())) or "body",
                message=str(err.get("msg", "Invalid value")),
            )
            for err in exc.errors()
        ]
        return _error_response(
            status_code=422,
            code="validation_error",
            message="Request validation failed",
            fields=fields,
        )

    @application.exception_handler(IntegrityError)
    async def handle_integrity_error(_: Request, __: IntegrityError) -> JSONResponse:
        return _error_response(
            status_code=409,
            code="conflict",
            message="Request conflicts with existing data.",
        )

    @application.exception_handler(StarletteHTTPException)
    async def handle_http_exception(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = _HTTP_STATUS_CODES.get(
            exc.status_code,
            "internal_error" if exc.status_code >= 500 else "http_error",
        )
        if exc.status_code >= 500:
            message = "An unexpected error occurred."
        else:
            detail = exc.detail if isinstance(exc.detail, str) else "Request failed."
            message = redact_sensitive_text(detail)
        return _error_response(
            status_code=exc.status_code,
            code=code,
            message=message,
            headers=dict(exc.headers) if exc.headers else None,
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "Unhandled exception on %s %s: %s",
            request.method,
            request.url.path,
            redact_sensitive_text(repr(exc)),
        )
        return _error_response(
            status_code=500,
            code="internal_error",
            message="An unexpected error occurred.",
        )

    application.include_router(api_router)
    return application


app = create_app()
