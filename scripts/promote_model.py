import argparse
import shutil
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.model_registry_service import load_registry, promote_model


def main():
    parser = argparse.ArgumentParser(description="Promote a registered model to staging or production.")
    parser.add_argument("--version", required=True)
    parser.add_argument("--target-status", required=True, choices=["staging", "production", "archived"])
    args = parser.parse_args()

    updated = promote_model(args.version, args.target_status)
    model_path = Path(updated["model_path"])
    if args.target_status in {"staging", "production"} and model_path.exists():
        destination = Path("models") / args.target_status / model_path.name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(model_path, destination)
    print(updated)


if __name__ == "__main__":
    main()
