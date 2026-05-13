from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Pothole MLOps System"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    database_url: str = "sqlite:///./pothole_system.db"
    model_path: str = "models/production/best.pt"
    model_version: str = "production-v1"
    mlflow_tracking_uri: str = "./mlruns"
    mlflow_experiment_name: str = "pothole-detection"
    upload_dir: str = "uploads"
    output_dir: str = "outputs"
    log_dir: str = "logs"
    reports_dir: str = "reports"
    registry_path: str = "model_registry/registry.json"
    max_image_size_mb: int = 10
    max_video_size_mb: int = 200
    allowed_image_types: str = "image/jpeg,image/png,image/jpg"
    allowed_video_types: str = "video/mp4,video/mov,video/avi,video/x-msvideo"
    default_confidence_threshold: float = 0.25
    default_frame_skip: int = 3
    low_confidence_threshold: float = 0.45
    api_rate_limit_per_minute: int = 120
    retraining_candidates_dir: str = "data/retraining_candidates"
    dashboard_api_base_url: str = "http://localhost:8000"
    geocoding_provider: str = "osm"
    geocoding_user_agent: str = "pothole-mlops-system/1.0"
    geocoding_timeout_seconds: int = 10
    google_maps_api_key: str = ""
    gps_public_exact_enabled: bool = False
    gps_access_token: str = ""
    duplicate_distance_meters: float = 35.0
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)

    @field_validator("default_confidence_threshold", "low_confidence_threshold")
    @classmethod
    def validate_threshold(cls, value: float) -> float:
        if not 0 <= value <= 1:
            raise ValueError("Thresholds must be between 0 and 1.")
        return value

    @property
    def allowed_image_type_list(self) -> List[str]:
        return [item.strip() for item in self.allowed_image_types.split(",") if item.strip()]

    @property
    def allowed_video_type_list(self) -> List[str]:
        return [item.strip() for item in self.allowed_video_types.split(",") if item.strip()]

    def ensure_directories(self) -> None:
        directories = [
            self.upload_dir,
            self.output_dir,
            self.log_dir,
            self.reports_dir,
            self.retraining_candidates_dir,
            Path(self.model_path).parent,
            Path(self.registry_path).parent,
        ]
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
