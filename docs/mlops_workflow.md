# MLOps Workflow

This project implements a lean but complete MLOps lifecycle:

1. Dataset validation with `scripts/validate_dataset.py`.
2. Config-driven YOLO training with MLflow tracking through `scripts/train.py`.
3. Evaluation and benchmarking with report generation in `scripts/evaluate.py`.
4. Lightweight model registration in `model_registry/registry.json`.
5. Promotion into `models/staging/` or `models/production/`.
6. Production inference logging into SQLite.
7. Low-confidence and failed predictions copied into `data/retraining_candidates/`.

The design stays lightweight by using local storage and SQLite, while preserving clear upgrade paths toward cloud storage, managed registries, and orchestration later.
