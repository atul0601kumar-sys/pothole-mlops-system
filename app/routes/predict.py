from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.inference import run_image_inference, run_video_inference
from app.schemas import (
    ImagePredictionResponse,
    VideoJobCreateResponse,
    VideoJobStatusResponse,
    VideoPredictionResponse,
)
from app.services.video_job_service import video_job_manager
from app.utils.file_utils import save_upload_file, validate_image_file
from app.utils.security import rate_limit_dependency

router = APIRouter(prefix="/predict", tags=["prediction"], dependencies=[Depends(rate_limit_dependency)])


@router.post("/image", response_model=ImagePredictionResponse)
def predict_image(file: UploadFile = File(...), db: Session = Depends(get_db)):
    settings = get_settings()
    upload_path = save_upload_file(
        upload=file,
        destination_dir=settings.upload_dir,
        max_size_mb=settings.max_image_size_mb,
        allowed_types=settings.allowed_image_type_list,
    )
    validate_image_file(upload_path)
    return run_image_inference(upload_path, Path(settings.output_dir), db)


@router.post("/video", response_model=VideoPredictionResponse)
def predict_video(
    file: UploadFile = File(...),
    confidence_threshold: float = Form(default=get_settings().default_confidence_threshold),
    frame_skip: int = Form(default=get_settings().default_frame_skip),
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
    return run_video_inference(upload_path, Path(settings.output_dir), db, safe_confidence, safe_frame_skip)


@router.post("/video/live", response_model=VideoJobCreateResponse)
def predict_video_live(
    file: UploadFile = File(...),
    confidence_threshold: float = Form(default=get_settings().default_confidence_threshold),
    frame_skip: int = Form(default=get_settings().default_frame_skip),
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
    job_id = video_job_manager.create_job(upload_path.name)
    video_job_manager.start_video_job(
        job_id=job_id,
        video_path=upload_path,
        output_dir=Path(settings.output_dir),
        confidence_threshold=safe_confidence,
        frame_skip=safe_frame_skip,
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
