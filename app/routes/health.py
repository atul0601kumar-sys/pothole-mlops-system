from datetime import datetime

from fastapi import APIRouter

from app.config import get_settings
from app.model_loader import model_manager
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check():
    settings = get_settings()
    return {
        "status": "ok",
        "environment": settings.app_env,
        "model_loaded": model_manager.model is not None,
        "timestamp": datetime.utcnow(),
    }
