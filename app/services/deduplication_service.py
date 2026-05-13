import uuid

from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import InferenceRecord
from app.utils.location_utils import haversine_distance_meters


def assign_duplicate_group_id(db: Session, latitude: float | None, longitude: float | None) -> str | None:
    if latitude is None or longitude is None:
        return None
    threshold = get_settings().duplicate_distance_meters
    records = (
        db.query(InferenceRecord)
        .filter(InferenceRecord.latitude.is_not(None))
        .filter(InferenceRecord.longitude.is_not(None))
        .all()
    )
    for record in records:
        distance = haversine_distance_meters(latitude, longitude, record.latitude, record.longitude)
        if distance <= threshold:
            group_id = record.duplicate_group_id or uuid.uuid4().hex[:12]
            if record.duplicate_group_id is None:
                record.duplicate_group_id = group_id
                db.flush()
            return group_id
    return None
