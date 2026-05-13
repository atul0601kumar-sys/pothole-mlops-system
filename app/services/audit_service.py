from sqlalchemy.orm import Session

from app.database import AuditLog, User


def create_audit_log(
    db: Session,
    entity_type: str,
    entity_id: int,
    action: str,
    actor: User,
    changes_json: dict,
) -> AuditLog:
    log = AuditLog(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        actor_username=actor.username,
        actor_role=actor.role,
        changes_json=changes_json,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log
