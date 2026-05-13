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


def _apply_history_filters(
    query,
    severity: str | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    project_id: int | None = None,
    confidence_min: float | None = None,
    confidence_max: float | None = None,
    repair_status: str | None = None,
):
    if severity:
        query = query.filter(InferenceRecord.severity_summary == severity)
    if search:
        like_value = f"%{search}%"
        query = query.filter(
            or_(
                InferenceRecord.file_name.ilike(like_value),
                InferenceRecord.road_name.ilike(like_value),
                InferenceRecord.area_name.ilike(like_value),
            )
        )
    if date_from:
        query = query.filter(func.date(InferenceRecord.created_at) >= date_from)
    if date_to:
        query = query.filter(func.date(InferenceRecord.created_at) <= date_to)
    if project_id is not None:
        query = query.filter(InferenceRecord.project_id == project_id)
    if confidence_min is not None:
        query = query.filter(InferenceRecord.average_confidence >= confidence_min)
    if confidence_max is not None:
        query = query.filter(InferenceRecord.average_confidence <= confidence_max)
    if repair_status:
        query = query.filter(InferenceRecord.workflow_status == repair_status)
    return query


def list_history(
    db: Session,
    severity: str | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    project_id: int | None = None,
    confidence_min: float | None = None,
    confidence_max: float | None = None,
    repair_status: str | None = None,
    offset: int = 0,
    limit: int = 100,
):
    query = db.query(InferenceRecord)
    query = _apply_history_filters(
        query,
        severity=severity,
        search=search,
        date_from=date_from,
        date_to=date_to,
        project_id=project_id,
        confidence_min=confidence_min,
        confidence_max=confidence_max,
        repair_status=repair_status,
    )
    total = query.count()
    items = query.order_by(InferenceRecord.created_at.desc()).offset(offset).limit(limit).all()
    return items, total


def get_history_records(
    db: Session,
    severity: str | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    project_id: int | None = None,
    confidence_min: float | None = None,
    confidence_max: float | None = None,
    repair_status: str | None = None,
):
    query = db.query(InferenceRecord)
    query = _apply_history_filters(
        query,
        severity=severity,
        search=search,
        date_from=date_from,
        date_to=date_to,
        project_id=project_id,
        confidence_min=confidence_min,
        confidence_max=confidence_max,
        repair_status=repair_status,
    )
    return query.order_by(InferenceRecord.created_at.desc()).all()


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


def get_analytics(db: Session):
    base_query = db.query(InferenceRecord).filter(InferenceRecord.input_type.in_(SUPPORTED_MONITORING_TYPES))
    records = base_query.order_by(InferenceRecord.created_at.asc()).all()

    images_processed = sum(1 for record in records if record.input_type == "image")
    videos_processed = sum(1 for record in records if record.input_type == "video")
    total_detections = int(sum(record.total_detections or 0 for record in records))
    average_confidence = (
        float(sum(record.average_confidence or 0.0 for record in records) / len(records))
        if records
        else 0.0
    )

    severity_counts = {"High": 0, "Medium": 0, "Low": 0}
    critical_status_exclusions = {"repaired", "rejected"}
    critical_severity = 0
    detections_by_date: dict[str, int] = {}
    roadwise_counts: dict[str, int] = {}
    repair_status_counts: dict[str, int] = {}

    for record in records:
        severity = (record.severity_summary or "None").title()
        if severity in severity_counts:
            severity_counts[severity] += int(record.total_detections or 0)
        if severity == "High" and (record.workflow_status or "detected") not in critical_status_exclusions:
            critical_severity += int(record.total_detections or 0)

        date_key = str(record.created_at.date())
        detections_by_date[date_key] = detections_by_date.get(date_key, 0) + int(record.total_detections or 0)

        road_key = record.road_name or record.area_name or record.city or "Unknown"
        roadwise_counts[road_key] = roadwise_counts.get(road_key, 0) + int(record.total_detections or 0)

        workflow_status = record.workflow_status or "detected"
        repair_status_counts[workflow_status] = repair_status_counts.get(workflow_status, 0) + 1

    severity_distribution = [
        {"severity": severity, "count": count}
        for severity, count in severity_counts.items()
    ]
    detections_over_time = [
        {"date": date, "pothole_count": count}
        for date, count in sorted(detections_by_date.items(), key=lambda item: item[0])
    ]
    roadwise_potholes = [
        {"road_name": road_name, "pothole_count": pothole_count}
        for road_name, pothole_count in sorted(roadwise_counts.items(), key=lambda item: item[1], reverse=True)[:6]
    ]
    repair_status_distribution = [
        {"status": status, "count": count}
        for status, count in sorted(repair_status_counts.items(), key=lambda item: item[1], reverse=True)
    ]

    return {
        "total_detections": total_detections,
        "high_severity": severity_counts["High"],
        "medium_severity": severity_counts["Medium"],
        "low_severity": severity_counts["Low"],
        "critical_severity": critical_severity,
        "average_confidence": average_confidence,
        "videos_processed": videos_processed,
        "images_processed": images_processed,
        "severity_distribution": severity_distribution,
        "detections_over_time": detections_over_time,
        "roadwise_potholes": roadwise_potholes,
        "repair_status_distribution": repair_status_distribution,
    }
