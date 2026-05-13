import hashlib
import logging
import shutil
from datetime import datetime
from pathlib import Path
from typing import BinaryIO

from fastapi import HTTPException, UploadFile, status
from PIL import Image

from app.config import get_settings

logger = logging.getLogger(__name__)


def _timestamped_name(original_name: str) -> str:
    stamp = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    cleaned = Path(original_name).name.replace(" ", "_")
    return f"{stamp}_{cleaned}"


def save_upload_file(upload: UploadFile, destination_dir: str, max_size_mb: int, allowed_types: list[str]) -> Path:
    settings = get_settings()
    destination = Path(destination_dir)
    destination.mkdir(parents=True, exist_ok=True)

    if upload.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {upload.content_type}",
        )

    upload.file.seek(0, 2)
    size = upload.file.tell()
    upload.file.seek(0)
    if size > max_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {max_size_mb} MB limit.",
        )

    target = destination / _timestamped_name(upload.filename or "uploaded.bin")
    with target.open("wb") as buffer:
        shutil.copyfileobj(upload.file, buffer)
    logger.info("Saved upload to %s", target)
    return target


def validate_image_file(file_path: Path) -> None:
    try:
        with Image.open(file_path) as image:
            image.verify()
            if image.format not in {"JPEG", "PNG"}:
                raise ValueError(image.format)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Uploaded file is not a valid image.")


def file_sha256(file_path: Path) -> str:
    hasher = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def copy_to_retraining_bucket(source_path: Path, subfolder: str) -> Path:
    settings = get_settings()
    destination_dir = Path(settings.retraining_candidates_dir) / subfolder
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination_path = destination_dir / source_path.name
    shutil.copy2(source_path, destination_path)
    return destination_path
