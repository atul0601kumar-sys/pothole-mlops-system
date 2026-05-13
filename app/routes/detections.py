from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import AuditLog, DetectionComment, InferenceRecord, get_db
from app.schemas import (
    AuditLogResponse,
    DetectionCommentRequest,
    DetectionCommentResponse,
    DetectionWorkflowUpdateRequest,
    InferenceHistoryItem,
)
from app.services.audit_service import create_audit_log
from app.services.auth_service import get_current_user, require_roles
from app.utils.file_utils import save_upload_file, validate_image_file

router = APIRouter(prefix="/api/detections", tags=["detections"])

ALLOWED_WORKFLOW_STATUSES = {"detected", "verified", "assigned", "in_progress", "repaired", "rejected"}


def _get_detection_or_404(db: Session, detection_id: int) -> InferenceRecord:
    detection = db.query(InferenceRecord).filter(InferenceRecord.id == detection_id).first()
    if not detection:
        raise HTTPException(status_code=404, detail="Detection not found")
    return detection


@router.get("/{detection_id}", response_model=InferenceHistoryItem, dependencies=[Depends(require_roles("admin", "inspector", "viewer", "client"))])
def get_detection(detection_id: int, db: Session = Depends(get_db)):
    return _get_detection_or_404(db, detection_id)


@router.put("/{detection_id}/status", response_model=InferenceHistoryItem, dependencies=[Depends(require_roles("admin", "inspector"))])
def update_detection_status(
    detection_id: int,
    payload: DetectionWorkflowUpdateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if payload.workflow_status not in ALLOWED_WORKFLOW_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid workflow status")
    detection = _get_detection_or_404(db, detection_id)
    changes = {
        "old_workflow_status": detection.workflow_status,
        "new_workflow_status": payload.workflow_status,
        "old_assigned_contractor": detection.assigned_contractor,
        "new_assigned_contractor": payload.assigned_contractor,
        "old_repair_deadline": detection.repair_deadline,
        "new_repair_deadline": payload.repair_deadline,
    }
    detection.workflow_status = payload.workflow_status
    detection.assigned_contractor = payload.assigned_contractor
    detection.repair_deadline = payload.repair_deadline
    db.commit()
    db.refresh(detection)
    create_audit_log(db, "detection", detection.id, "workflow_status_updated", current_user, changes)
    return detection


@router.post("/{detection_id}/comments", response_model=DetectionCommentResponse, dependencies=[Depends(require_roles("admin", "inspector", "viewer", "client"))])
def add_detection_comment(
    detection_id: int,
    payload: DetectionCommentRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    _get_detection_or_404(db, detection_id)
    comment = DetectionComment(
        detection_id=detection_id,
        comment=payload.comment,
        author_username=current_user.username,
        author_role=current_user.role,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    create_audit_log(
        db,
        "detection",
        detection_id,
        "comment_added",
        current_user,
        {"comment_id": comment.id, "comment_preview": payload.comment[:120]},
    )
    return comment


@router.get("/{detection_id}/comments", response_model=list[DetectionCommentResponse], dependencies=[Depends(require_roles("admin", "inspector", "viewer", "client"))])
def list_detection_comments(detection_id: int, db: Session = Depends(get_db)):
    _get_detection_or_404(db, detection_id)
    return (
        db.query(DetectionComment)
        .filter(DetectionComment.detection_id == detection_id)
        .order_by(DetectionComment.created_at.desc())
        .all()
    )


@router.post("/{detection_id}/repair-images", response_model=InferenceHistoryItem, dependencies=[Depends(require_roles("admin", "inspector"))])
def upload_repair_images(
    detection_id: int,
    before_image: UploadFile | None = File(default=None),
    after_image: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    detection = _get_detection_or_404(db, detection_id)
    if before_image is None and after_image is None:
        raise HTTPException(status_code=400, detail="Provide before_image and/or after_image")

    changes: dict = {}
    if before_image is not None:
        before_path = save_upload_file(
            upload=before_image,
            destination_dir="outputs/repair_before",
            max_size_mb=10,
            allowed_types=["image/jpeg", "image/png", "image/jpg"],
        )
        validate_image_file(before_path)
        changes["old_before_repair_image_path"] = detection.before_repair_image_path
        changes["new_before_repair_image_path"] = str(before_path)
        detection.before_repair_image_path = str(before_path)

    if after_image is not None:
        after_path = save_upload_file(
            upload=after_image,
            destination_dir="outputs/repair_after",
            max_size_mb=10,
            allowed_types=["image/jpeg", "image/png", "image/jpg"],
        )
        validate_image_file(after_path)
        changes["old_after_repair_image_path"] = detection.after_repair_image_path
        changes["new_after_repair_image_path"] = str(after_path)
        detection.after_repair_image_path = str(after_path)

    db.commit()
    db.refresh(detection)
    create_audit_log(db, "detection", detection.id, "repair_images_uploaded", current_user, changes)
    return detection


@router.get("/{detection_id}/audit-logs", response_model=list[AuditLogResponse], dependencies=[Depends(require_roles("admin", "inspector", "viewer"))])
def list_detection_audit_logs(detection_id: int, db: Session = Depends(get_db)):
    _get_detection_or_404(db, detection_id)
    return (
        db.query(AuditLog)
        .filter(AuditLog.entity_type == "detection", AuditLog.entity_id == detection_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )


@router.delete("/{detection_id}", dependencies=[Depends(require_roles("admin"))])
def delete_detection(
    detection_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    detection = _get_detection_or_404(db, detection_id)
    db.query(DetectionComment).filter(DetectionComment.detection_id == detection_id).delete()
    db.query(AuditLog).filter(AuditLog.entity_type == "detection", AuditLog.entity_id == detection_id).delete()
    db.delete(detection)
    db.commit()
    create_audit_log(
        db,
        "detection",
        detection_id,
        "deleted",
        current_user,
        {"file_name": detection.file_name, "status": detection.workflow_status},
    )
    return {"detail": "Detection deleted"}
