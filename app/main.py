import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import auth, catalog, children, content, enrollment, notify, plan, records
from app.bootstrap import init_db
from app.config import settings
from app.scheduler import shutdown_scheduler, start_scheduler
from app.response import (
    AppError,
    app_error_handler,
    error_response,
    ok,
    validation_error_handler,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables and seed preset data on startup.
    init_db()
    # Start the in-process reminder scheduler. Disable via GROWTREE_ENABLE_SCHEDULER=0
    # (e.g. under pytest, where ticks would run against the test DB).
    if os.getenv("GROWTREE_ENABLE_SCHEDULER", "1") != "0":
        start_scheduler()
    try:
        yield
    finally:
        shutdown_scheduler()


app = FastAPI(
    title=settings.app_name,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)

app.include_router(auth.router)
app.include_router(children.router)
app.include_router(catalog.router)
app.include_router(enrollment.router)
app.include_router(records.router)
app.include_router(notify.router)
app.include_router(content.router)
app.include_router(plan.router)


@app.get("/api/health")
def health():
    return ok({"status": "up", "app": settings.app_name})


# Serve the built frontend (production). In dev, the Vite server proxies /api.
# Real asset files are served directly; any other non-API path falls back to
# index.html so the Vue client-side router handles deep links and refreshes.
if os.path.isdir(settings.frontend_dist):
    assets_dir = os.path.join(settings.frontend_dist, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    index_file = os.path.join(settings.frontend_dist, "index.html")

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        # Don't hijack API routes; let them 404 as JSON if unmatched.
        if full_path.startswith("api/"):
            return error_response(404, 404, "接口不存在")
        candidate = os.path.join(settings.frontend_dist, full_path)
        if full_path and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(index_file)
