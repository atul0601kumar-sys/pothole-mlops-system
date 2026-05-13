import json
from datetime import datetime
from pathlib import Path
from typing import Any

from app.config import get_settings


def _registry_path() -> Path:
    settings = get_settings()
    path = Path(settings.registry_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(json.dumps({"models": []}, indent=2), encoding="utf-8")
    return path


def load_registry() -> dict[str, Any]:
    return json.loads(_registry_path().read_text(encoding="utf-8"))


def save_registry(payload: dict[str, Any]) -> None:
    _registry_path().write_text(json.dumps(payload, indent=2), encoding="utf-8")


def register_model_entry(entry: dict[str, Any]) -> dict[str, Any]:
    registry = load_registry()
    entry = {**entry, "registered_at": datetime.utcnow().isoformat()}
    registry["models"].append(entry)
    save_registry(registry)
    return entry


def promote_model(version: str, target_status: str) -> dict[str, Any]:
    registry = load_registry()
    updated = None
    for model in registry["models"]:
        if model["version"] == version:
            model["status"] = target_status
            model["updated_at"] = datetime.utcnow().isoformat()
            updated = model
        elif target_status == "production" and model.get("status") == "production":
            model["status"] = "archived"
            model["updated_at"] = datetime.utcnow().isoformat()
    if not updated:
        raise ValueError(f"Model version {version} not found.")
    save_registry(registry)
    return updated
