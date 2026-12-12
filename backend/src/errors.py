from enum import StrEnum

from flask import Flask, Response, jsonify
from flask_pydantic import ValidationError
from pydantic import ValidationError as PydanticValidationError
from werkzeug.exceptions import HTTPException


class HttpCode(StrEnum):
    BadRequest = "BadRequest"
    Unauthorized = "Unauthorized"
    Forbidden = "Forbidden"
    NotFound = "NotFound"
    MethodNotAllowed = "MethodNotAllowed"
    Conflict = "Conflict"
    UnprocessableEntity = "UnprocessableEntity"
    TooManyRequests = "TooManyRequests"
    InternalServerError = "InternalServerError"


HTTP_CODE_STATUS: dict[HttpCode, int] = {
    HttpCode.BadRequest: 400,
    HttpCode.Unauthorized: 401,
    HttpCode.Forbidden: 403,
    HttpCode.NotFound: 404,
    HttpCode.MethodNotAllowed: 405,
    HttpCode.Conflict: 409,
    HttpCode.UnprocessableEntity: 422,
    HttpCode.TooManyRequests: 429,
    HttpCode.InternalServerError: 500,
}

STATUS_TO_HTTP_CODE: dict[int, HttpCode] = {
    status: code for code, status in HTTP_CODE_STATUS.items()
}

class AppError(Exception):
    def __init__(self, error: HttpCode | str, message: str) -> None:
        super().__init__(message)
        self.error = error
        self.message = message


def _error_response(error: str | StrEnum, message: str, status_code: int) -> Response:
    value = error.value if isinstance(error, StrEnum) else error
    response = jsonify({"error": value, "message": message})
    response.status_code = status_code
    return response

def _format_validation_error(err: ValidationError) -> str:
    parts: list[str] = []
    for source in ("body_params", "query_params", "form_params", "path_params"):
        items = getattr(err, source, None) or []
        for item in items:
            loc = ".".join(str(x) for x in item.get("loc", ()))
            msg = item.get("msg", "Invalid value")
            parts.append(f"{loc}: {msg}" if loc else msg)
    return "; ".join(parts) or "Ошибка валидации"


def _format_pydantic_validation_error(err: PydanticValidationError) -> str:
    parts: list[str] = []
    for item in err.errors():
        loc = ".".join(str(x) for x in item.get("loc", ()))
        msg = item.get("msg", "Invalid value")
        parts.append(f"{loc}: {msg}" if loc else msg)
    return "; ".join(parts) or "Ошибка валидации"

def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError) -> Response:
        status_code = HTTP_CODE_STATUS[err.error] if isinstance(err.error, HttpCode) else 400
        return _error_response(err.error, err.message, status_code)

    @app.errorhandler(ValidationError)
    def handle_validation_error(err: ValidationError) -> Response:
        return _error_response(
            HttpCode.BadRequest,
            _format_validation_error(err),
            HTTP_CODE_STATUS[HttpCode.BadRequest],
        )
    
    @app.errorhandler(PydanticValidationError)
    def handle_pydantic_validation_error(err: PydanticValidationError) -> Response:
        return _error_response(
            HttpCode.BadRequest,
            _format_pydantic_validation_error(err),
            HTTP_CODE_STATUS[HttpCode.BadRequest],
        )

    @app.errorhandler(HTTPException)
    def handle_http_error(err: HTTPException) -> Response:
        status_code = err.code or 500
        fallback = HttpCode.InternalServerError if status_code >= 500 else HttpCode.BadRequest
        error = STATUS_TO_HTTP_CODE.get(status_code, fallback)
        response = _error_response(error, err.description or err.name, status_code)
        for header, value in err.get_headers():
            if header.lower() != "content-type":
                response.headers[header] = value
        return response
    
    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception) -> Response:
        app.logger.exception("Unhandled exception: %s", err)
        return _error_response(
            HttpCode.InternalServerError,
            "Internal server error",
            HTTP_CODE_STATUS[HttpCode.InternalServerError],
        )
