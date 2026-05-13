import argparse
import json
import time
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import mlflow
import numpy as np
from ultralytics import YOLO

from app.config import get_settings


def benchmark(model: YOLO, sample_dir: Path, conf: float) -> dict:
    images = sorted([path for path in sample_dir.rglob("*") if path.suffix.lower() in {".jpg", ".jpeg", ".png"}])[:10]
    if not images:
        return {"benchmark_avg_seconds": 0.0}
    durations = []
    for image in images:
        start = time.perf_counter()
        model.predict(source=str(image), conf=conf, verbose=False)
        durations.append(time.perf_counter() - start)
    return {"benchmark_avg_seconds": float(np.mean(durations))}


def main():
    parser = argparse.ArgumentParser(description="Evaluate a YOLO pothole detector and save reports.")
    parser.add_argument("--model", default="models/production/best.pt")
    parser.add_argument("--data", default="data/data.yaml")
    parser.add_argument("--conf", type=float, default=0.25)
    args = parser.parse_args()

    settings = get_settings()
    reports_dir = Path(settings.reports_dir) / "evaluation"
    reports_dir.mkdir(parents=True, exist_ok=True)

    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    mlflow.set_experiment(settings.mlflow_experiment_name)

    model = YOLO(args.model)
    with mlflow.start_run(run_name="evaluation"):
        results = model.val(data=args.data, conf=args.conf, project=str(reports_dir), name="val", plots=True)
        metrics = {
            "precision": float(results.results_dict.get("metrics/precision(B)", 0.0)),
            "recall": float(results.results_dict.get("metrics/recall(B)", 0.0)),
            "mAP50": float(results.results_dict.get("metrics/mAP50(B)", 0.0)),
            "mAP50_95": float(results.results_dict.get("metrics/mAP50-95(B)", 0.0)),
        }
        metrics["f1"] = (
            2 * metrics["precision"] * metrics["recall"] / max(metrics["precision"] + metrics["recall"], 1e-9)
        )
        metrics.update(benchmark(model, Path("data/processed"), args.conf))
        mlflow.log_metrics(metrics)

        save_dir = Path(results.save_dir)
        if save_dir.exists():
            for item in save_dir.iterdir():
                mlflow.log_artifact(str(item), artifact_path="evaluation")
        report_path = reports_dir / "evaluation_summary.json"
        report_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
