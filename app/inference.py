import logging
import subprocess
import time
from pathlib import Path
from typing import Callable

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image
from sqlalchemy.orm import Session

from app.config import get_settings
from app.model_loader import model_manager
from app.schemas import DetectionItem
from app.services.deduplication_service import assign_duplicate_group_id
from app.services.history_service import create_inference_record
from app.utils.file_utils import copy_to_retraining_bucket

logger = logging.getLogger(__name__)


def _location_payload(location: dict | None) -> dict | None:
    if not location:
        return None
    return {
        "latitude": location.get("latitude"),
        "longitude": location.get("longitude"),
        "road_name": location.get("road_name"),
        "area_name": location.get("area_name"),
        "city": location.get("city"),
        "state": location.get("state"),
        "country": location.get("country"),
        "pincode": location.get("pincode"),
        "location_source": location.get("location_source", "unknown"),
        "location_status": location.get("location_status", "not_found"),
    }


def classify_severity(bbox: list[float], image_width: int, image_height: int) -> str:
    x1, y1, x2, y2 = bbox
    area_ratio = ((x2 - x1) * (y2 - y1)) / max(image_width * image_height, 1)
    if area_ratio < 0.03:
        return "Low"
    if area_ratio < 0.09:
        return "Medium"
    return "High"


def _max_severity(detections: list[DetectionItem]) -> str:
    rank = {"Low": 1, "Medium": 2, "High": 3}
    return max((item.severity for item in detections), key=lambda value: rank[value], default="None")


def _severity_rank(severity: str) -> int:
    return {"Low": 1, "Medium": 2, "High": 3}.get(severity, 0)


def _convert_video_for_browser(source_path: Path) -> Path:
    browser_path = source_path.with_name(f"{source_path.stem}_web.mp4")
    ffmpeg_executable = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg_executable,
        "-y",
        "-i",
        str(source_path),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        str(browser_path),
    ]
    try:
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if browser_path.exists():
            return browser_path
    except (subprocess.SubprocessError, FileNotFoundError) as exc:
        logger.warning("Browser video conversion failed for %s: %s", source_path, exc)
    return source_path


def run_image_inference(
    image_path: Path,
    output_dir: Path,
    db: Session,
    location: dict | None = None,
    project_id: int | None = None,
    confidence_threshold: float | None = None,
) -> dict:
    settings = get_settings()
    model = model_manager.load_model()
    image = Image.open(image_path).convert("RGB")
    image_np = np.array(image)
    height, width = image_np.shape[:2]

    start = time.perf_counter()
    results = model.predict(
        source=image_np,
        conf=confidence_threshold if confidence_threshold is not None else settings.default_confidence_threshold,
        device=model_manager.device,
        verbose=False,
    )
    inference_time = time.perf_counter() - start

    result = results[0]
    plotted = result.plot()
    output_path = output_dir / f"annotated_{image_path.stem}.jpg"
    cv2.imwrite(str(output_path), cv2.cvtColor(plotted, cv2.COLOR_RGB2BGR))

    detections: list[DetectionItem] = []
    confidences: list[float] = []
    for box in result.boxes:
        bbox = box.xyxy[0].tolist()
        confidence = float(box.conf[0].item())
        class_id = int(box.cls[0].item())
        severity = classify_severity(bbox, width, height)
        detections.append(
            DetectionItem(
                class_id=class_id,
                class_name=model_manager.class_names[class_id] if model_manager.class_names else str(class_id),
                confidence=confidence,
                bbox=[round(value, 2) for value in bbox],
                severity=severity,
            )
        )
        confidences.append(confidence)

    average_confidence = round(sum(confidences) / len(confidences), 4) if confidences else 0.0
    max_severity = _max_severity(detections)

    if average_confidence < settings.low_confidence_threshold or not detections:
        copy_to_retraining_bucket(image_path, "low_confidence_or_failed")
        copy_to_retraining_bucket(output_path, "annotated_samples")

    create_inference_record(
        db,
        file_name=image_path.name,
        input_type="image",
        project_id=project_id,
        uploaded_file_path=str(image_path),
        output_file_path=str(output_path),
        total_detections=len(detections),
        average_confidence=average_confidence,
        inference_time=inference_time,
        severity_summary=max_severity,
        model_version=settings.model_version,
        status="success",
        workflow_status="detected",
        latitude=location.get("latitude") if location else None,
        longitude=location.get("longitude") if location else None,
        road_name=location.get("road_name") if location else None,
        area_name=location.get("area_name") if location else None,
        city=location.get("city") if location else None,
        state=location.get("state") if location else None,
        country=location.get("country") if location else None,
        pincode=location.get("pincode") if location else None,
        location_source=location.get("location_source") if location else "unknown",
        duplicate_group_id=assign_duplicate_group_id(
            db,
            location.get("latitude") if location else None,
            location.get("longitude") if location else None,
        ),
        metadata_json={"detections": [item.model_dump() for item in detections]},
    )

    return {
        "file_name": image_path.name,
        "total_potholes": len(detections),
        "detections": [item.model_dump() for item in detections],
        "average_confidence": average_confidence,
        "max_severity": max_severity,
        "inference_time": round(inference_time, 4),
        "annotated_image_path": str(output_path),
        "model_version": settings.model_version,
        "location": _location_payload(location),
        "location_status": location.get("location_status", "not_found") if location else "not_found",
        "location_source": location.get("location_source", "unknown") if location else "unknown",
        "project_id": project_id,
    }


def run_video_inference(
    video_path: Path,
    output_dir: Path,
    db: Session,
    confidence_threshold: float,
    frame_skip: int,
    location: dict | None = None,
    project_id: int | None = None,
    progress_callback: Callable[[dict], None] | None = None,
    preview_frame_path: Path | None = None,
) -> dict:
    settings = get_settings()
    model = model_manager.load_model()

    capture = cv2.VideoCapture(str(video_path))
    fps = capture.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    output_path = output_dir / f"annotated_{video_path.stem}.mp4"
    writer = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

    confidences: list[float] = []
    frames_processed = 0
    frames_with_detections = 0
    frame_index = 0
    peak_potholes = 0
    severity_summary = {"Low": 0, "Medium": 0, "High": 0}
    key_frames: list[dict] = []
    keyframes_dir = output_dir / "keyframes"
    keyframes_dir.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()

    while True:
        success, frame = capture.read()
        if not success:
            break

        if frame_skip > 1 and frame_index % frame_skip != 0:
            writer.write(frame)
            frame_index += 1
            continue

        results = model.predict(
            source=frame,
            conf=confidence_threshold,
            device=model_manager.device,
            verbose=False,
        )
        result = results[0]
        annotated = result.plot()
        writer.write(cv2.cvtColor(annotated, cv2.COLOR_RGB2BGR))
        frames_processed += 1
        frame_index += 1
        if preview_frame_path is not None:
            cv2.imwrite(str(preview_frame_path), cv2.cvtColor(annotated, cv2.COLOR_RGB2BGR))

        frame_detection_count = len(result.boxes)
        peak_potholes = max(peak_potholes, frame_detection_count)
        if frame_detection_count > 0:
            frames_with_detections += 1

        frame_severities: list[str] = []

        for box in result.boxes:
            confidences.append(float(box.conf[0].item()))
            bbox = box.xyxy[0].tolist()
            severity = classify_severity(bbox, width, height)
            severity_summary[severity] += 1
            frame_severities.append(severity)

        highest_frame_severity = max(frame_severities, key=_severity_rank, default="None")
        if highest_frame_severity == "High" and len(key_frames) < 6:
            keyframe_path = keyframes_dir / f"{video_path.stem}_frame_{frame_index}.jpg"
            cv2.imwrite(str(keyframe_path), cv2.cvtColor(annotated, cv2.COLOR_RGB2BGR))
            key_frames.append(
                {
                    "frame_index": frame_index,
                    "severity": highest_frame_severity,
                    "path": str(keyframe_path),
                }
            )

        if progress_callback is not None:
            progress_callback(
                {
                    "progress_percent": round((frame_index / max(total_frames, 1)) * 100, 2),
                    "frames_processed": frames_processed,
                    "total_frames": total_frames,
                    "peak_potholes": peak_potholes,
                    "frames_with_detections": frames_with_detections,
                    "average_confidence": round(sum(confidences) / len(confidences), 4) if confidences else 0.0,
                }
            )

    capture.release()
    writer.release()
    processing_time = time.perf_counter() - start
    average_confidence = round(sum(confidences) / len(confidences), 4) if confidences else 0.0
    final_output_path = _convert_video_for_browser(output_path) if output_path.exists() else output_path
    status = "success" if final_output_path.exists() else "failed"

    if average_confidence < settings.low_confidence_threshold or peak_potholes == 0:
        copy_to_retraining_bucket(video_path, "video_low_confidence_or_failed")

    create_inference_record(
        db,
        file_name=video_path.name,
        input_type="video",
        project_id=project_id,
        uploaded_file_path=str(video_path),
        output_file_path=str(final_output_path),
        total_detections=peak_potholes,
        average_confidence=average_confidence,
        inference_time=processing_time,
        severity_summary="N/A",
        model_version=settings.model_version,
        status=status,
        workflow_status="detected",
        latitude=location.get("latitude") if location else None,
        longitude=location.get("longitude") if location else None,
        road_name=location.get("road_name") if location else None,
        area_name=location.get("area_name") if location else None,
        city=location.get("city") if location else None,
        state=location.get("state") if location else None,
        country=location.get("country") if location else None,
        pincode=location.get("pincode") if location else None,
        location_source=location.get("location_source") if location else "unknown",
        duplicate_group_id=assign_duplicate_group_id(
            db,
            location.get("latitude") if location else None,
            location.get("longitude") if location else None,
        ),
        metadata_json={
            "frames_processed": frames_processed,
            "frame_skip": frame_skip,
            "peak_potholes": peak_potholes,
            "frames_with_detections": frames_with_detections,
            "counting_mode": "peak_live_potholes",
            "severity_summary": severity_summary,
            "key_frames": key_frames,
        },
    )

    return {
        "file_name": video_path.name,
        "total_detections": peak_potholes,
        "total_unique_potholes": peak_potholes,
        "peak_potholes": peak_potholes,
        "frames_with_detections": frames_with_detections,
        "average_confidence": average_confidence,
        "processing_time": round(processing_time, 4),
        "output_video_path": str(final_output_path),
        "model_version": settings.model_version,
        "frames_processed": frames_processed,
        "frame_skip": frame_skip,
        "severity_summary": severity_summary,
        "key_frames": key_frames,
        "location": _location_payload(location),
        "location_status": location.get("location_status", "not_found") if location else "not_found",
        "location_source": location.get("location_source", "unknown") if location else "unknown",
        "project_id": project_id,
    }
