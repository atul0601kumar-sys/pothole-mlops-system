from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import HistoryResponse
from app.services.auth_service import require_roles
from app.services.history_service import list_history

router = APIRouter(prefix="/history", tags=["history"], dependencies=[Depends(require_roles("admin", "inspector", "viewer", "client"))])


@router.get("", response_model=HistoryResponse)
def get_history(
    severity: str | None = None,
    search: str | None = None,
    date_from: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    date_to: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    project_id: int | None = Query(default=None, ge=1),
    confidence_min: float | None = Query(default=None, ge=0.0, le=1.0),
    confidence_max: float | None = Query(default=None, ge=0.0, le=1.0),
    repair_status: str | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    items, total = list_history(
        db,
        severity=severity,
        search=search,
        date_from=date_from,
        date_to=date_to,
        project_id=project_id,
        confidence_min=confidence_min,
        confidence_max=confidence_max,
        repair_status=repair_status,
        offset=offset,
        limit=limit,
    )
    return {"items": items, "total": total}
