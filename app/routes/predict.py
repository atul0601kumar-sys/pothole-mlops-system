from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.inference import run_image_inference, run_video_inference
from app.schemas import ImagePredictionResponse, VideoPredictionResponse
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
