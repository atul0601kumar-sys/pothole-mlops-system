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
    location: dict[str, Any] | None = None
    location_status: str = "not_found"
    location_source: str = "unknown"
    project_id: int | None = None


class VideoPredictionResponse(BaseModel):
    file_name: str
    total_detections: int
    total_unique_potholes: int
    peak_potholes: int
    frames_with_detections: int
    average_confidence: float
    processing_time: float
    output_video_path: str
    model_version: str
    frames_processed: int
    frame_skip: int
    severity_summary: dict[str, int]
    key_frames: list[dict[str, Any]] = []
    location: dict[str, Any] | None = None
    location_status: str = "not_found"
    location_source: str = "unknown"
    project_id: int | None = None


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
    workflow_status: str | None = None
    project_id: int | None = None
    assigned_contractor: str | None = None
    repair_deadline: str | None = None
    before_repair_image_path: str | None = None
    after_repair_image_path: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    road_name: str | None = None
    area_name: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    pincode: str | None = None
    location_source: str | None = None
    duplicate_group_id: str | None = None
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


class SeverityDistributionPoint(BaseModel):
    severity: str
    count: int


class RoadwisePotholePoint(BaseModel):
    road_name: str
    pothole_count: int


class RepairStatusPoint(BaseModel):
    status: str
    count: int


class DetectionOverTimePoint(BaseModel):
    date: str
    pothole_count: int


class MonitoringAnalyticsResponse(BaseModel):
    total_detections: int
    high_severity: int
    medium_severity: int
    low_severity: int
    critical_severity: int
    average_confidence: float
    videos_processed: int
    images_processed: int
    severity_distribution: list[SeverityDistributionPoint]
    detections_over_time: list[DetectionOverTimePoint]
    roadwise_potholes: list[RoadwisePotholePoint]
    repair_status_distribution: list[RepairStatusPoint]


class HistoryResponse(BaseModel):
    items: List[InferenceHistoryItem]
    total: int


class ErrorResponse(BaseModel):
    detail: str = Field(..., examples=["Unsupported file type"])


class MapDetectionsResponse(BaseModel):
    type: str
    features: list[dict[str, Any]]


class ProjectBase(BaseModel):
    name: str
    client_name: str
    road_name: str | None = None
    area: str | None = None
    city: str | None = None
    state: str | None = None
    start_date: str | None = None
    status: str = "active"


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: str | None = None
    client_name: str | None = None
    road_name: str | None = None
    area: str | None = None
    city: str | None = None
    state: str | None = None
    start_date: str | None = None
    status: str | None = None


class ProjectResponse(ProjectBase):
    id: int
    created_at: datetime
    detections_count: int = 0

    class Config:
        from_attributes = True


class ProjectDetailResponse(ProjectResponse):
    detections: list[InferenceHistoryItem] = []


class DetectionWorkflowUpdateRequest(BaseModel):
    workflow_status: str
    assigned_contractor: str | None = None
    repair_deadline: str | None = None


class DetectionCommentRequest(BaseModel):
    comment: str = Field(..., min_length=1, max_length=2000)


class DetectionCommentResponse(BaseModel):
    id: int
    detection_id: int
    comment: str
    author_username: str
    author_role: str
    created_at: datetime

    class Config:
        from_attributes = True


class AuditLogResponse(BaseModel):
    id: int
    entity_type: str
    entity_id: int
    action: str
    actor_username: str
    actor_role: str
    changes_json: dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True


class ReportPreviewSummary(BaseModel):
    total_records: int
    total_detections: int
    average_confidence: float
    high_severity: int
    medium_severity: int
    low_severity: int
    critical_open: int


class ReportHistoryItem(BaseModel):
    id: int
    file_name: str
    report_format: str
    file_path: str
    severity: str | None = None
    project_id: int | None = None
    date_from: str | None = None
    date_to: str | None = None
    total_records: int
    generated_by: str
    created_at: datetime

    class Config:
        from_attributes = True


class ReportGenerateResponse(BaseModel):
    id: int
    file_name: str
    report_format: str
    download_url: str
    total_records: int
    created_at: datetime
