from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import InferenceRecord, Project, get_db
from app.schemas import ProjectCreate, ProjectDetailResponse, ProjectResponse, ProjectUpdate
from app.services.auth_service import require_roles

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _project_to_response(db: Session, project: Project) -> dict:
    detections_count = db.query(InferenceRecord).filter(InferenceRecord.project_id == project.id).count()
    return {
        "id": project.id,
        "name": project.name,
        "client_name": project.client_name,
        "road_name": project.road_name,
        "area": project.area,
        "city": project.city,
        "state": project.state,
        "start_date": project.start_date,
        "status": project.status,
        "created_at": project.created_at,
        "detections_count": detections_count,
    }


@router.post("", response_model=ProjectResponse, dependencies=[Depends(require_roles("admin", "inspector"))])
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    project = Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return _project_to_response(db, project)


@router.get("", response_model=list[ProjectResponse], dependencies=[Depends(require_roles("admin", "inspector", "viewer", "client"))])
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.created_at.desc()).all()
    return [_project_to_response(db, project) for project in projects]


@router.get("/{project_id}", response_model=ProjectDetailResponse, dependencies=[Depends(require_roles("admin", "inspector", "viewer", "client"))])
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    detections = (
        db.query(InferenceRecord)
        .filter(InferenceRecord.project_id == project_id)
        .order_by(InferenceRecord.created_at.desc())
        .all()
    )
    payload = _project_to_response(db, project)
    payload["detections"] = detections
    return payload


@router.put("/{project_id}", response_model=ProjectResponse, dependencies=[Depends(require_roles("admin", "inspector"))])
def update_project(project_id: int, payload: ProjectUpdate, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, key, value)
    db.commit()
    db.refresh(project)
    return _project_to_response(db, project)


@router.delete("/{project_id}", dependencies=[Depends(require_roles("admin", "inspector"))])
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db.query(InferenceRecord).filter(InferenceRecord.project_id == project_id).update({"project_id": None})
    db.delete(project)
    db.commit()
    return {"detail": "Project deleted"}
