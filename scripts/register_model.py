import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.model_registry_service import register_model_entry


def main():
    parser = argparse.ArgumentParser(description="Register a trained model in the lightweight registry.")
    parser.add_argument("--version", required=True)
    parser.add_argument("--dataset-version", required=True)
    parser.add_argument("--model-path", required=True)
    parser.add_argument("--status", default="staging", choices=["staging", "production", "archived"])
    parser.add_argument("--metrics-file", default="")
    args = parser.parse_args()

    metrics = {}
    if args.metrics_file and Path(args.metrics_file).exists():
        metrics = json.loads(Path(args.metrics_file).read_text(encoding="utf-8"))

    entry = register_model_entry(
        {
            "version": args.version,
            "dataset_version": args.dataset_version,
            "model_path": args.model_path,
            "status": args.status,
            "metrics": metrics,
        }
    )
    print(json.dumps(entry, indent=2))


if __name__ == "__main__":
    main()
