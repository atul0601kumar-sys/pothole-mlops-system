import argparse
import json
import time
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import mlflow
import torch
import yaml
from ultralytics import YOLO

from app.config import get_settings


def load_config(config_path: str) -> dict:
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def main():
    parser = argparse.ArgumentParser(description="Train YOLO pothole detector with MLflow tracking.")
    parser.add_argument("--config", default="configs/training.yaml")
    args = parser.parse_args()

    settings = get_settings()
    config = load_config(args.config)
    configured_device = config.get("device", "auto")
    if configured_device == "auto":
        device = "0" if torch.cuda.is_available() else "cpu"
    else:
        device = configured_device

    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    mlflow.set_experiment(config["experiment_name"])

    with mlflow.start_run(run_name=config.get("run_name", "training-run")):
        mlflow.log_params(
            {
                "dataset_version": config["dataset_version"],
                "epochs": config["epochs"],
                "batch": config["batch"],
                "lr0": config["lr0"],
                "optimizer": config["optimizer"],
                "imgsz": config["imgsz"],
                "device": device,
                "resume": config.get("resume", False),
            }
        )

        model_source = config["model_source"]
        model = YOLO(model_source)
        start = time.perf_counter()
        try:
            results = model.train(
                data=config["dataset_yaml"],
                epochs=config["epochs"],
                batch=config["batch"],
                imgsz=config["imgsz"],
                lr0=config["lr0"],
                optimizer=config["optimizer"],
                project=config["project"],
                name=config["name"],
                device=device,
                patience=config.get("patience", 20),
                workers=config.get("workers", 2),
                resume=config.get("resume", False),
                save_period=config.get("save_period", -1),
            )
        except TypeError as exc:
            if "SPPF.__init__" in str(exc) and str(model_source).endswith(".pt"):
                raise RuntimeError(
                    "The configured training checkpoint is incompatible with the installed Ultralytics version. "
                    "Use a clean base model such as 'yolov8n.pt' for training and keep 'models/production/best.pt' for inference only."
                ) from exc
            raise
        training_time = time.perf_counter() - start
        metrics = getattr(results, "results_dict", {}) or {}
        mlflow.log_metric("training_time_seconds", training_time)
        for key, value in metrics.items():
            if isinstance(value, (int, float)):
                mlflow.log_metric(key.replace("/", "_"), value)

        save_dir = Path(results.save_dir)
        best_path = save_dir / "weights" / "best.pt"
        last_path = save_dir / "weights" / "last.pt"
        if best_path.exists():
            mlflow.log_artifact(str(best_path), artifact_path="models")
        if last_path.exists():
            mlflow.log_artifact(str(last_path), artifact_path="models")
        metrics_path = save_dir / "metrics.json"
        metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        mlflow.log_artifact(str(metrics_path), artifact_path="metrics")


if __name__ == "__main__":
    main()
