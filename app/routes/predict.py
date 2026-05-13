from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Project, get_db
from app.inference import run_image_inference, run_video_inference
from app.schemas import (
    ImagePredictionResponse,
    VideoJobCreateResponse,
    VideoJobStatusResponse,
    VideoPredictionResponse,
)
from app.services.video_job_service import video_job_manager
from app.services.location_metadata_service import location_metadata_service
from app.utils.file_utils import save_upload_file, validate_image_file
from app.utils.security import rate_limit_dependency

router = APIRouter(tags=["prediction"], dependencies=[Depends(rate_limit_dependency)])


def _optional_location(
    latitude: float | None,
    longitude: float | None,
    road_name: str | None,
    area_name: str | None,
    city: str | None,
    state: str | None,
    pincode: str | None,
    country: str | None,
    location_source: str = "manual",
) -> dict | None:
    if latitude is None and longitude is None and not any([road_name, area_name, city, state, pincode, country]):
        return None
    return {
        "latitude": latitude,
        "longitude": longitude,
        "road_name": road_name,
        "area_name": area_name,
        "city": city,
        "state": state,
        "pincode": pincode,
        "country": country,
        "location_source": location_source,
    }


def _validate_project_id(db: Session, project_id: int | None) -> int | None:
    if project_id is None:
        return None
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Project not found")
    return project_id


@router.post("/image", response_model=ImagePredictionResponse)
@router.post("/api/predict/image", response_model=ImagePredictionResponse)
def predict_image(
    file: UploadFile = File(...),
    confidence_threshold: float | None = Form(default=None),
    latitude: float | None = Form(default=None),
    longitude: float | None = Form(default=None),
    road_name: str | None = Form(default=None),
    area_name: str | None = Form(default=None),
    city: str | None = Form(default=None),
    state: str | None = Form(default=None),
    pincode: str | None = Form(default=None),
    country: str | None = Form(default=None),
    location_source: str | None = Form(default=None),
    project_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    upload_path = save_upload_file(
        upload=file,
        destination_dir=settings.upload_dir,
        max_size_mb=settings.max_image_size_mb,
        allowed_types=settings.allowed_image_type_list,
    )
    validate_image_file(upload_path)
    extracted = location_metadata_service.extract_image_location(upload_path)
    manual = _optional_location(
        latitude,
        longitude,
        road_name,
        area_name,
        city,
        state,
        pincode,
        country,
        location_source=location_source or "manual",
    )
    location = location_metadata_service.merge_location_sources(extracted, manual)
    valid_project_id = _validate_project_id(db, project_id)
    safe_confidence = None if confidence_threshold is None else min(max(confidence_threshold, 0.0), 1.0)
    return run_image_inference(
        upload_path,
        Path(settings.output_dir),
        db,
        location=location,
        project_id=valid_project_id,
        confidence_threshold=safe_confidence,
    )


@router.post("/video", response_model=VideoPredictionResponse)
@router.post("/api/predict/video", response_model=VideoPredictionResponse)
def predict_video(
    file: UploadFile = File(...),
    confidence_threshold: float = Form(default=get_settings().default_confidence_threshold),
    frame_skip: int = Form(default=get_settings().default_frame_skip),
    latitude: float | None = Form(default=None),
    longitude: float | None = Form(default=None),
    road_name: str | None = Form(default=None),
    area_name: str | None = Form(default=None),
    city: str | None = Form(default=None),
    state: str | None = Form(default=None),
    pincode: str | None = Form(default=None),
    country: str | None = Form(default=None),
    location_source: str | None = Form(default=None),
    project_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    upload_path = save_upload_file(
        upload=file,
        destination_dir=settings.upload_dir,
        max_size_mb=settings.max_video_size_mb,
        allowed_types=settings.allowed_video_type_list,
    )
    safe_frame_skip = max(1, frame_skip)
    safe_confidence = min(max(confidence_threshold, 0.0), 1.0)
    extracted = location_metadata_service.extract_video_location(upload_path)
    manual = _optional_location(
        latitude,
        longitude,
        road_name,
        area_name,
        city,
        state,
        pincode,
        country,
        location_source=location_source or "manual",
    )
    location = location_metadata_service.merge_location_sources(extracted, manual)
    valid_project_id = _validate_project_id(db, project_id)
    return run_video_inference(
        upload_path,
        Path(settings.output_dir),
        db,
        safe_confidence,
        safe_frame_skip,
        location=location,
        project_id=valid_project_id,
    )


@router.post("/video/live", response_model=VideoJobCreateResponse)
@router.post("/api/predict/video/live", response_model=VideoJobCreateResponse)
def predict_video_live(
    file: UploadFile = File(...),
    confidence_threshold: float = Form(default=get_settings().default_confidence_threshold),
    frame_skip: int = Form(default=get_settings().default_frame_skip),
    latitude: float | None = Form(default=None),
    longitude: float | None = Form(default=None),
    road_name: str | None = Form(default=None),
    area_name: str | None = Form(default=None),
    city: str | None = Form(default=None),
    state: str | None = Form(default=None),
    pincode: str | None = Form(default=None),
    country: str | None = Form(default=None),
    location_source: str | None = Form(default=None),
    project_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    upload_path = save_upload_file(
        upload=file,
        destination_dir=settings.upload_dir,
        max_size_mb=settings.max_video_size_mb,
        allowed_types=settings.allowed_video_type_list,
    )
    safe_frame_skip = max(1, frame_skip)
    safe_confidence = min(max(confidence_threshold, 0.0), 1.0)
    extracted = location_metadata_service.extract_video_location(upload_path)
    manual = _optional_location(
        latitude,
        longitude,
        road_name,
        area_name,
        city,
        state,
        pincode,
        country,
        location_source=location_source or "manual",
    )
    location = location_metadata_service.merge_location_sources(extracted, manual)
    valid_project_id = _validate_project_id(db, project_id)
    job_id = video_job_manager.create_job(upload_path.name)
    video_job_manager.start_video_job(
        job_id=job_id,
        video_path=upload_path,
        output_dir=Path(settings.output_dir),
        confidence_threshold=safe_confidence,
        frame_skip=safe_frame_skip,
        location=location,
        project_id=valid_project_id,
    )
    return {"job_id": job_id, "status": "queued", "file_name": upload_path.name}


@router.get("/video/live/{job_id}", response_model=VideoJobStatusResponse)
def get_live_video_job(job_id: str):
    job = video_job_manager.get_job(job_id)
    if not job:
        return {
            "job_id": job_id,
            "status": "failed",
            "file_name": "",
            "progress_percent": 0.0,
            "frames_processed": 0,
            "total_frames": 0,
            "peak_potholes": 0,
            "frames_with_detections": 0,
            "average_confidence": 0.0,
            "current_frame_path": None,
            "output_video_path": None,
            "error": "Video job not found.",
            "result": None,
        }
    return job
