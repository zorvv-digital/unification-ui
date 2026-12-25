"""One error shape for every endpoint: `{error, message, fields?}`. `message` is shown to people."""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, status: int, error: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.status = status
        self.body = {"error": error, "message": message, **extra}


def not_authenticated() -> ApiError:
    return ApiError(401, "not_authenticated", "Please log in.")


def not_found() -> ApiError:
    return ApiError(404, "not_found", "Not found.")


def validation_error(fields: dict[str, str]) -> ApiError:
    return ApiError(422, "validation_error", next(iter(fields.values())), fields=fields)


def _field_message(error: dict[str, Any]) -> str:
    # Messages raised by our own validators arrive as "Value error, <message>".
    return error["msg"].removeprefix("Value error, ")


def add_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def on_api_error(_: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(exc.body, exc.status)

    @app.exception_handler(RequestValidationError)
    async def on_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        fields = {
            ".".join(str(part) for part in e["loc"][1:]) or "body": _field_message(e)
            for e in exc.errors()
        }
        return JSONResponse(validation_error(fields).body, 422)

    @app.exception_handler(HTTPException)
    async def on_http_exception(_: Request, exc: HTTPException) -> JSONResponse:
        error = "not_found" if exc.status_code == 404 else "http_error"
        return JSONResponse({"error": error, "message": f"{exc.detail}."}, exc.status_code)
