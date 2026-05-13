from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, create_engine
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
    metadata_json = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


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
