import threading
import uuid
from copy import deepcopy
from pathlib import Path

from app.database import db_session
from app.inference import run_video_inference


class VideoJobManager:
    def __init__(self):
        self._jobs: dict[str, dict] = {}
        self._lock = threading.Lock()

    def create_job(self, file_name: str) -> str:
        job_id = uuid.uuid4().hex
        with self._lock:
            self._jobs[job_id] = {
                "job_id": job_id,
                "status": "queued",
                "file_name": file_name,
                "progress_percent": 0.0,
                "frames_processed": 0,
                "total_frames": 0,
                "peak_potholes": 0,
                "frames_with_detections": 0,
                "average_confidence": 0.0,
                "current_frame_path": None,
                "output_video_path": None,
                "location": None,
                "location_status": "not_found",
                "location_source": "unknown",
                "error": None,
                "result": None,
            }
        return job_id

    def update_job(self, job_id: str, **kwargs) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].update(kwargs)

    def get_job(self, job_id: str) -> dict | None:
        with self._lock:
            payload = self._jobs.get(job_id)
            return deepcopy(payload) if payload else None

    def start_video_job(
        self,
        job_id: str,
        video_path: Path,
        output_dir: Path,
        confidence_threshold: float,
        frame_skip: int,
        location: dict | None = None,
        project_id: int | None = None,
    ) -> None:
        thread = threading.Thread(
            target=self._run_job,
            args=(job_id, video_path, output_dir, confidence_threshold, frame_skip, location, project_id),
            daemon=True,
        )
        thread.start()

    def _run_job(
        self,
        job_id: str,
        video_path: Path,
        output_dir: Path,
        confidence_threshold: float,
        frame_skip: int,
        location: dict | None,
        project_id: int | None,
    ) -> None:
        self.update_job(job_id, status="processing")
        preview_dir = output_dir / "live_previews" / job_id
        preview_dir.mkdir(parents=True, exist_ok=True)
        current_frame_path = preview_dir / "current_frame.jpg"

        def progress_callback(payload: dict) -> None:
            update_payload = dict(payload)
            if current_frame_path.exists():
                update_payload["current_frame_path"] = str(current_frame_path)
            self.update_job(job_id, **update_payload)

        try:
            with db_session() as db:
                result = run_video_inference(
                    video_path=video_path,
                    output_dir=output_dir,
                    db=db,
                    confidence_threshold=confidence_threshold,
                    frame_skip=frame_skip,
                    location=location,
                    project_id=project_id,
                    progress_callback=progress_callback,
                    preview_frame_path=current_frame_path,
                )
            self.update_job(
                job_id,
                status="completed",
                progress_percent=100.0,
                output_video_path=result["output_video_path"],
                result=result,
                location=result.get("location"),
                location_status=result.get("location_status", "not_found"),
                location_source=result.get("location_source", "unknown"),
                peak_potholes=result["peak_potholes"],
                frames_with_detections=result["frames_with_detections"],
                average_confidence=result["average_confidence"],
                frames_processed=result["frames_processed"],
            )
        except Exception as exc:
            self.update_job(job_id, status="failed", error=str(exc))


video_job_manager = VideoJobManager()
