import logging
from pathlib import Path

import numpy as np
import torch
from ultralytics import YOLO

from app.config import get_settings

logger = logging.getLogger(__name__)


class ModelManager:
    def __init__(self):
        self.settings = get_settings()
        self.model = None
        self.device = "cpu"
        self.class_names: list[str] = []

    def load_model(self) -> YOLO:
        if self.model is not None:
            return self.model

        model_path = Path(self.settings.model_path)
        if not model_path.exists():
            raise FileNotFoundError(f"Model not found at {model_path}")

        self.device = "cuda:0" if torch.cuda.is_available() else "cpu"
        logger.info("Loading model from %s on %s", model_path, self.device)
        self.model = YOLO(str(model_path))
        self.class_names = list(self.model.names.values()) if isinstance(self.model.names, dict) else list(self.model.names)
        self._warmup()
        return self.model

    def _warmup(self) -> None:
        if self.model is None:
            return
        dummy = np.zeros((640, 640, 3), dtype=np.uint8)
        try:
            self.model.predict(dummy, device=self.device, verbose=False)
            logger.info("Model warm-up complete.")
        except Exception as exc:
            logger.warning("Model warm-up failed but startup can continue: %s", exc)

    def get_info(self) -> dict:
        loaded = self.model is not None
        return {
            "model_path": self.settings.model_path,
            "model_version": self.settings.model_version,
            "device": self.device,
            "loaded": loaded,
            "classes": self.class_names,
        }


model_manager = ModelManager()
