from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import InferenceRecord
from app.database import get_db
from app.schemas import MonitoringAnalyticsResponse, MonitoringSummary, TrendPoint
from app.services.auth_service import require_roles
from app.services.history_service import get_analytics, get_monitoring_summary, get_trends, list_history

router = APIRouter(prefix="/monitoring", tags=["monitoring"], dependencies=[Depends(require_roles("admin", "inspector", "viewer"))])


@router.get("/summary", response_model=MonitoringSummary)
def monitoring_summary(db: Session = Depends(get_db)):
    payload = get_monitoring_summary(db)
    payload["model_version"] = get_settings().model_version
    return payload


@router.get("/trends", response_model=list[TrendPoint])
def monitoring_trends(db: Session = Depends(get_db)):
    return get_trends(db)


@router.get("/analytics", response_model=MonitoringAnalyticsResponse)
def monitoring_analytics(db: Session = Depends(get_db)):
    return get_analytics(db)


@router.get("/low-confidence")
def low_confidence_predictions(db: Session = Depends(get_db)):
    items, total = list_history(db, limit=200)
    filtered = [
        item
        for item in items
        if item.input_type in {"image", "video"}
        and item.average_confidence < get_settings().low_confidence_threshold
    ]
    return {"items": filtered, "total": len(filtered)}
