from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.database import InferenceRecord

SUPPORTED_MONITORING_TYPES = ("image", "video")


def create_inference_record(db: Session, **kwargs) -> InferenceRecord:
    record = InferenceRecord(**kwargs)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_history(
    db: Session,
    severity: str | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = 100,
):
    query = db.query(InferenceRecord)
    if severity:
        query = query.filter(InferenceRecord.severity_summary == severity)
    if search:
        like_value = f"%{search}%"
        query = query.filter(InferenceRecord.file_name.ilike(like_value))
    if date_from:
        query = query.filter(func.date(InferenceRecord.created_at) >= date_from)
    if date_to:
        query = query.filter(func.date(InferenceRecord.created_at) <= date_to)
    total = query.count()
    items = query.order_by(InferenceRecord.created_at.desc()).limit(limit).all()
    return items, total


def get_monitoring_summary(db: Session):
    total_predictions = (
        db.query(func.count(InferenceRecord.id))
        .filter(InferenceRecord.input_type.in_(SUPPORTED_MONITORING_TYPES))
        .scalar()
        or 0
    )
    images_processed = (
        db.query(func.count(InferenceRecord.id))
        .filter(InferenceRecord.input_type == "image")
        .scalar()
        or 0
    )
    videos_processed = (
        db.query(func.count(InferenceRecord.id))
        .filter(InferenceRecord.input_type == "video")
        .scalar()
        or 0
    )
    potholes_detected = (
        db.query(func.coalesce(func.sum(InferenceRecord.total_detections), 0))
        .filter(InferenceRecord.input_type.in_(SUPPORTED_MONITORING_TYPES))
        .scalar()
        or 0
    )
    average_confidence = (
        db.query(func.coalesce(func.avg(InferenceRecord.average_confidence), 0.0))
        .filter(InferenceRecord.input_type.in_(SUPPORTED_MONITORING_TYPES))
        .scalar()
        or 0.0
    )
    average_inference_time = (
        db.query(func.coalesce(func.avg(InferenceRecord.inference_time), 0.0))
        .filter(InferenceRecord.input_type.in_(SUPPORTED_MONITORING_TYPES))
        .scalar()
        or 0.0
    )
    low_confidence_predictions = (
        db.query(func.count(InferenceRecord.id))
        .filter(InferenceRecord.input_type.in_(SUPPORTED_MONITORING_TYPES))
        .filter(InferenceRecord.average_confidence < 0.45)
        .scalar()
        or 0
    )
    failed_predictions = (
        db.query(func.count(InferenceRecord.id))
        .filter(InferenceRecord.input_type.in_(SUPPORTED_MONITORING_TYPES))
        .filter(InferenceRecord.status != "success")
        .scalar()
        or 0
    )
    return {
        "total_predictions": total_predictions,
        "images_processed": images_processed,
        "videos_processed": videos_processed,
        "potholes_detected": int(potholes_detected),
        "average_confidence": float(average_confidence),
        "average_inference_time": float(average_inference_time),
        "low_confidence_predictions": low_confidence_predictions,
        "failed_predictions": failed_predictions,
    }


def get_trends(db: Session):
    rows = (
        db.query(
            func.date(InferenceRecord.created_at).label("date"),
            func.count(InferenceRecord.id).label("total_predictions"),
            func.coalesce(func.avg(InferenceRecord.average_confidence), 0.0).label("average_confidence"),
            func.coalesce(func.avg(InferenceRecord.inference_time), 0.0).label("average_inference_time"),
        )
        .filter(InferenceRecord.input_type.in_(SUPPORTED_MONITORING_TYPES))
        .group_by(func.date(InferenceRecord.created_at))
        .order_by(func.date(InferenceRecord.created_at))
        .all()
    )
    return [
        {
            "date": str(row.date),
            "total_predictions": int(row.total_predictions),
            "average_confidence": float(row.average_confidence),
            "average_inference_time": float(row.average_inference_time),
        }
        for row in rows
    ]
