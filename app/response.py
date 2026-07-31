from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def ok(data: Any = None, msg: str = "") -> dict:
    """Standard success envelope: {code:0, data, msg}."""
    return {"code": 0, "data": data, "msg": msg}


def error_response(status_code: int, code: int, msg: str) -> JSONResponse:
    """Standard error envelope with a given HTTP status."""
    return JSONResponse(
        status_code=status_code,
        content={"code": code, "data": None, "msg": msg},
    )


class AppError(Exception):
    """Business error carrying an HTTP status, business code, and message."""

    def __init__(self, msg: str, status_code: int = 400, code: int = 1):
        self.msg = msg
        self.status_code = status_code
        self.code = code
        super().__init__(msg)


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return error_response(exc.status_code, exc.code, exc.msg)


async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Render FastAPI request-validation failures in the standard envelope."""
    first = exc.errors()[0] if exc.errors() else {}
    loc = ".".join(str(x) for x in first.get("loc", []) if x != "body")
    msg = first.get("msg", "参数错误")
    detail = f"{loc}: {msg}" if loc else msg
    return error_response(422, 422, f"参数校验失败 ({detail})")
