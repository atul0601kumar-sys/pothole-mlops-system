from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field


class DetectionItem(BaseModel):
    class_id: int
    class_name: str
    confidence: float
    bbox: List[float]
    severity: str


class ImagePredictionResponse(BaseModel):
    file_name: str
    total_potholes: int
    detections: List[DetectionItem]
    average_confidence: float
    max_severity: str
    inference_time: float
    annotated_image_path: str
    model_version: str


class VideoPredictionResponse(BaseModel):
    file_name: str
    total_detections: int
    peak_potholes: int
    frames_with_detections: int
    average_confidence: float
    processing_time: float
    output_video_path: str
    model_version: str
    frames_processed: int
    frame_skip: int


class VideoJobCreateResponse(BaseModel):
    job_id: str
    status: str
    file_name: str


class VideoJobStatusResponse(BaseModel):
    job_id: str
    status: str
    file_name: str
    progress_percent: float
    frames_processed: int
    total_frames: int
    peak_potholes: int
    frames_with_detections: int
    average_confidence: float
    current_frame_path: str | None = None
    output_video_path: str | None = None
    error: str | None = None
    result: dict[str, Any] | None = None


class HealthResponse(BaseModel):
    status: str
    environment: str
    model_loaded: bool
    timestamp: datetime


class ModelInfoResponse(BaseModel):
    model_path: str
    model_version: str
    device: str
    loaded: bool
    classes: List[str]


class InferenceHistoryItem(BaseModel):
    id: int
    file_name: str
    input_type: str
    uploaded_file_path: str
    output_file_path: str
    total_detections: int
    average_confidence: float
    inference_time: float
    severity_summary: str
    model_version: str
    status: str
    metadata_json: dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True


class MonitoringSummary(BaseModel):
    total_predictions: int
    images_processed: int
    videos_processed: int
    potholes_detected: int
    average_confidence: float
    average_inference_time: float
    low_confidence_predictions: int
    failed_predictions: int
    model_version: str


class TrendPoint(BaseModel):
    date: str
    total_predictions: int
    average_confidence: float
    average_inference_time: float


class HistoryResponse(BaseModel):
    items: List[InferenceHistoryItem]
    total: int


class ErrorResponse(BaseModel):
    detail: str = Field(..., examples=["Unsupported file type"])
