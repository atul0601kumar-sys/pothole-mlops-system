import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import init_db
from app.logging_config import configure_logging
from app.model_loader import model_manager
from app.routes.auth import router as auth_router
from app.routes.detections import router as detections_router
from app.routes.health import router as health_router
from app.routes.history import router as history_router
from app.routes.map import router as map_router
from app.routes.model import router as model_router
from app.routes.monitoring import router as monitoring_router
from app.routes.predict import router as predict_router
from app.routes.projects import router as projects_router
from app.routes.reports import router as reports_router

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Basic-to-moderate pothole detection platform with MLOps support.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s: %s", request.url.path, exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(model_router)
app.include_router(predict_router)
app.include_router(detections_router)
app.include_router(history_router)
app.include_router(map_router)
app.include_router(projects_router)
app.include_router(monitoring_router)
app.include_router(reports_router)
app.mount("/outputs", StaticFiles(directory=settings.output_dir), name="outputs")
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
