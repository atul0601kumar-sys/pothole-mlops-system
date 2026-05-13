import json
import logging
import subprocess
from pathlib import Path
from typing import Any

from PIL import ExifTags, Image

from app.services.geocoding_service import geocoding_service

logger = logging.getLogger(__name__)


class LocationMetadataService:
    def extract_image_location(self, image_path: Path) -> dict[str, Any]:
        try:
            with Image.open(image_path) as image:
                exif = image.getexif()
                if not exif:
                    return {"location_status": "not_found", "location_source": "unknown"}
                gps_tag = next((key for key, value in ExifTags.TAGS.items() if value == "GPSInfo"), None)
                gps_info = exif.get(gps_tag) if gps_tag else None
                if not gps_info:
                    return {"location_status": "not_found", "location_source": "unknown"}
                gps_parsed = {
                    ExifTags.GPSTAGS.get(key, str(key)): value for key, value in gps_info.items()
                }
                latitude = self._convert_gps_coordinate(
                    gps_parsed.get("GPSLatitude"), gps_parsed.get("GPSLatitudeRef")
                )
                longitude = self._convert_gps_coordinate(
                    gps_parsed.get("GPSLongitude"), gps_parsed.get("GPSLongitudeRef")
                )
                if latitude is None or longitude is None:
                    return {"location_status": "not_found", "location_source": "unknown"}
                return {
                    "latitude": latitude,
                    "longitude": longitude,
                    "location_status": "found",
                    "location_source": "exif",
                }
        except Exception as exc:
            logger.warning("Image GPS extraction failed for %s: %s", image_path, exc)
        return {"location_status": "not_found", "location_source": "unknown"}

    def extract_video_location(self, video_path: Path) -> dict[str, Any]:
        try:
            command = [
                "ffprobe",
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_entries",
                "format_tags:stream_tags",
                str(video_path),
            ]
            result = subprocess.run(command, capture_output=True, text=True, timeout=20, check=False)
            if result.returncode != 0 or not result.stdout.strip():
                return {"location_status": "not_found", "location_source": "unknown"}
            payload = json.loads(result.stdout)
            tags = {}
            tags.update(payload.get("format", {}).get("tags", {}))
            for stream in payload.get("streams", []):
                tags.update(stream.get("tags", {}))
            latitude, longitude = self._extract_coordinates_from_video_tags(tags)
            if latitude is None or longitude is None:
                return {"location_status": "not_found", "location_source": "unknown"}
            return {
                "latitude": latitude,
                "longitude": longitude,
                "location_status": "found",
                "location_source": "video_metadata",
            }
        except Exception as exc:
            logger.warning("Video GPS extraction failed for %s: %s", video_path, exc)
            return {"location_status": "not_found", "location_source": "unknown"}

    def enrich_location(self, location: dict[str, Any]) -> dict[str, Any]:
        latitude = location.get("latitude")
        longitude = location.get("longitude")
        geocoded = geocoding_service.reverse_geocode(latitude, longitude)
        merged = {**geocoded, **{k: v for k, v in location.items() if v not in (None, "", [])}}
        if latitude is not None and longitude is not None:
            merged.setdefault("location_status", "found")
        else:
            merged.setdefault("location_status", "not_found")
        merged.setdefault("location_source", "unknown")
        return merged

    def merge_location_sources(self, extracted: dict[str, Any], manual: dict[str, Any] | None) -> dict[str, Any]:
        manual = manual or {}
        merged = dict(extracted)
        for key, value in manual.items():
            if value not in (None, "") and merged.get(key) in (None, "", []):
                merged[key] = value
        if extracted.get("latitude") is None and extracted.get("longitude") is None:
            if manual.get("latitude") is not None:
                merged["latitude"] = manual.get("latitude")
            if manual.get("longitude") is not None:
                merged["longitude"] = manual.get("longitude")
            merged["location_source"] = manual.get("location_source", "manual") if manual else "unknown"
        elif extracted.get("location_source"):
            merged["location_source"] = extracted.get("location_source")
        else:
            merged["location_source"] = manual.get("location_source", "unknown")
        return self.enrich_location(merged)

    def _convert_gps_coordinate(self, coordinate, ref) -> float | None:
        if not coordinate:
            return None
        try:
            degrees = self._ratio_to_float(coordinate[0])
            minutes = self._ratio_to_float(coordinate[1])
            seconds = self._ratio_to_float(coordinate[2])
            decimal = degrees + minutes / 60 + seconds / 3600
            if ref in {"S", "W"}:
                decimal *= -1
            return round(decimal, 7)
        except Exception:
            return None

    def _ratio_to_float(self, value) -> float:
        if hasattr(value, "numerator") and hasattr(value, "denominator"):
            return float(value.numerator) / float(value.denominator)
        if isinstance(value, tuple) and len(value) == 2 and value[1]:
            return float(value[0]) / float(value[1])
        return float(value)

    def _extract_coordinates_from_video_tags(self, tags: dict[str, Any]) -> tuple[float | None, float | None]:
        candidates = [
            tags.get("location"),
            tags.get("com.apple.quicktime.location.ISO6709"),
        ]
        for candidate in candidates:
            if not candidate or not isinstance(candidate, str):
                continue
            parsed = self._parse_iso6709(candidate)
            if parsed != (None, None):
                return parsed
        lat_tag = tags.get("GPSLatitude") or tags.get("location_latitude")
        lon_tag = tags.get("GPSLongitude") or tags.get("location_longitude")
        try:
            if lat_tag is not None and lon_tag is not None:
                return float(lat_tag), float(lon_tag)
        except Exception:
            pass
        return None, None

    def _parse_iso6709(self, value: str) -> tuple[float | None, float | None]:
        try:
            cleaned = value.strip().rstrip("/")
            if cleaned.count("+") + cleaned.count("-") < 2:
                return None, None
            split_index = max(cleaned[1:].find("+"), cleaned[1:].find("-"))
            if split_index == -1:
                return None, None
            split_index += 1
            latitude = float(cleaned[:split_index])
            longitude = float(cleaned[split_index:])
            return latitude, longitude
        except Exception:
            return None, None


location_metadata_service = LocationMetadataService()
