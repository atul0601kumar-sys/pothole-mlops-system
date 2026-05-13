from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import InferenceRecord, get_db
from app.schemas import MapDetectionsResponse
from app.services.auth_service import require_roles
from app.utils.location_utils import mask_coordinates

router = APIRouter(prefix="/api/map", tags=["map"], dependencies=[Depends(require_roles("admin", "inspector", "viewer"))])


def _severity_marker_metadata(severity: str) -> dict:
    mapping = {
        "High": {"marker_color": "#d32f2f", "marker_size": "large", "priority": 3},
        "Medium": {"marker_color": "#f57c00", "marker_size": "medium", "priority": 2},
        "Low": {"marker_color": "#fbc02d", "marker_size": "small", "priority": 1},
        "N/A": {"marker_color": "#1976d2", "marker_size": "medium", "priority": 0},
        "None": {"marker_color": "#607d8b", "marker_size": "small", "priority": 0},
    }
    return mapping.get(severity or "None", mapping["None"])


def _risk_score(severity: str, confidence: float, total_detections: int) -> float:
    severity_weight = {"High": 0.9, "Medium": 0.6, "Low": 0.3}.get(severity, 0.2)
    raw_score = (severity_weight * 70) + (confidence * 20) + min(total_detections, 5) * 2
    return round(min(raw_score, 100.0), 2)


@router.get("/detections", response_model=MapDetectionsResponse)
def map_detections(
    include_exact: bool = Query(default=False),
    x_location_access_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    exact_allowed = settings.gps_public_exact_enabled or (
        include_exact and settings.gps_access_token and x_location_access_token == settings.gps_access_token
    )
    records = (
        db.query(InferenceRecord)
        .filter(InferenceRecord.input_type.in_(("image", "video")))
        .filter(InferenceRecord.latitude.is_not(None))
        .filter(InferenceRecord.longitude.is_not(None))
        .order_by(InferenceRecord.created_at.desc())
        .all()
    )

    duplicate_counts: dict[tuple[float, float], int] = {}
    for record in records:
        key = (round(record.latitude or 0.0, 5), round(record.longitude or 0.0, 5))
        duplicate_counts[key] = duplicate_counts.get(key, 0) + 1

    features = []
    for record in records:
        key = (round(record.latitude or 0.0, 5), round(record.longitude or 0.0, 5))
        marker_metadata = _severity_marker_metadata(record.severity_summary)
        latitude, longitude = (
            (record.latitude, record.longitude) if exact_allowed else mask_coordinates(record.latitude, record.longitude)
        )
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [longitude, latitude],
                },
                "properties": {
                    "id": record.id,
                    "file_name": record.file_name,
                    "input_type": record.input_type,
                    "project_id": record.project_id,
                    "severity": record.severity_summary,
                    "total_detections": record.total_detections,
                    "confidence": record.average_confidence,
                    "inference_time": record.inference_time,
                    "model_version": record.model_version,
                    "road_name": record.road_name,
                    "area_name": record.area_name,
                    "city": record.city,
                    "state": record.state,
                    "country": record.country,
                    "pincode": record.pincode,
                    "risk_score": _risk_score(record.severity_summary, record.average_confidence, record.total_detections),
                    "timestamp": record.created_at.isoformat(),
                    "image_url": record.output_file_path,
                    "repair_status": record.workflow_status,
                    "location_source": record.location_source,
                    "duplicate_group_id": record.duplicate_group_id,
                    "created_at": record.created_at.isoformat(),
                    "duplicate_location_count": duplicate_counts[key],
                    "is_duplicate_location": duplicate_counts[key] > 1,
                    "duplicate_location_key": f"{key[0]}:{key[1]}",
                    "duplicate_handling_design": "Locations within the configured Haversine distance share or inherit a duplicate_group_id for map clustering and review.",
                    "public_coordinates_masked": not exact_allowed,
                    **marker_metadata,
                },
            }
        )

    return {"type": "FeatureCollection", "features": features}
