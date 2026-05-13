from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import get_settings

settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class InferenceRecord(Base):
    __tablename__ = "inference_history"

    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String(255), nullable=False, index=True)
    input_type = Column(String(50), nullable=False, index=True)
    uploaded_file_path = Column(String(500), nullable=False)
    output_file_path = Column(String(500), nullable=False)
    total_detections = Column(Integer, default=0)
    average_confidence = Column(Float, default=0.0)
    inference_time = Column(Float, default=0.0)
    severity_summary = Column(String(50), default="None", index=True)
    model_version = Column(String(100), nullable=False)
    status = Column(String(50), default="success", index=True)
    workflow_status = Column(String(50), default="detected", index=True)
    project_id = Column(Integer, nullable=True, index=True)
    assigned_contractor = Column(String(255), nullable=True, index=True)
    repair_deadline = Column(String(50), nullable=True, index=True)
    before_repair_image_path = Column(String(500), nullable=True)
    after_repair_image_path = Column(String(500), nullable=True)
    latitude = Column(Float, nullable=True, index=True)
    longitude = Column(Float, nullable=True, index=True)
    road_name = Column(String(255), nullable=True, index=True)
    area_name = Column(String(255), nullable=True, index=True)
    city = Column(String(255), nullable=True, index=True)
    state = Column(String(255), nullable=True, index=True)
    country = Column(String(255), nullable=True, index=True)
    pincode = Column(String(50), nullable=True, index=True)
    location_source = Column(String(50), nullable=True, index=True)
    duplicate_group_id = Column(String(100), nullable=True, index=True)
    metadata_json = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class DetectionComment(Base):
    __tablename__ = "detection_comments"

    id = Column(Integer, primary_key=True, index=True)
    detection_id = Column(Integer, nullable=False, index=True)
    comment = Column(String(2000), nullable=False)
    author_username = Column(String(100), nullable=False, index=True)
    author_role = Column(String(50), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    entity_type = Column(String(100), nullable=False, index=True)
    entity_id = Column(Integer, nullable=False, index=True)
    action = Column(String(100), nullable=False, index=True)
    actor_username = Column(String(100), nullable=False, index=True)
    actor_role = Column(String(50), nullable=False, index=True)
    changes_json = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    client_name = Column(String(255), nullable=False, index=True)
    road_name = Column(String(255), nullable=True, index=True)
    area = Column(String(255), nullable=True, index=True)
    city = Column(String(255), nullable=True, index=True)
    state = Column(String(255), nullable=True, index=True)
    start_date = Column(String(50), nullable=True, index=True)
    status = Column(String(50), nullable=False, default="active", index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, index=True)
    is_active = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class ReportRecord(Base):
    __tablename__ = "report_history"

    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String(255), nullable=False, index=True)
    report_format = Column(String(20), nullable=False, index=True)
    file_path = Column(String(500), nullable=False)
    severity = Column(String(50), nullable=True, index=True)
    project_id = Column(Integer, nullable=True, index=True)
    date_from = Column(String(20), nullable=True)
    date_to = Column(String(20), nullable=True)
    total_records = Column(Integer, default=0)
    generated_by = Column(String(100), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()


def _ensure_sqlite_columns() -> None:
    if not settings.database_url.startswith("sqlite"):
        return
    inspector = inspect(engine)
    if "inference_history" not in inspector.get_table_names():
        return
    existing_columns = {column["name"] for column in inspector.get_columns("inference_history")}
    expected_columns = {
        "latitude": "FLOAT",
        "longitude": "FLOAT",
        "project_id": "INTEGER",
        "workflow_status": "VARCHAR(50)",
        "assigned_contractor": "VARCHAR(255)",
        "repair_deadline": "VARCHAR(50)",
        "before_repair_image_path": "VARCHAR(500)",
        "after_repair_image_path": "VARCHAR(500)",
        "road_name": "VARCHAR(255)",
        "area_name": "VARCHAR(255)",
        "city": "VARCHAR(255)",
        "state": "VARCHAR(255)",
        "country": "VARCHAR(255)",
        "pincode": "VARCHAR(50)",
        "location_source": "VARCHAR(50)",
        "duplicate_group_id": "VARCHAR(100)",
    }
    with engine.begin() as connection:
        for column_name, column_type in expected_columns.items():
            if column_name not in existing_columns:
                connection.execute(text(f"ALTER TABLE inference_history ADD COLUMN {column_name} {column_type}"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def db_session():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
