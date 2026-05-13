# Pothole MLOps System

Professional basic-to-moderate pothole detection platform built with FastAPI, Streamlit, YOLO, SQLite, MLflow, and Docker. It supports image and video inference, annotated outputs, experiment tracking, inference history, lightweight model registry, retraining candidate collection, and a monitoring dashboard.

## Architecture

- `app/`: FastAPI backend, inference services, database access, API routes, logging, and shared utilities.
- `dashboard/`: Streamlit dashboard for operations, history, and monitoring views.
- `scripts/`: Training, evaluation, dataset validation, model registration, promotion, and export workflows.
- `data/`: DVC-ready dataset structure and retraining candidate storage.
- `models/`: Production, staging, and archive model folders.
- `model_registry/`: Lightweight JSON registry for staged and promoted models.
- `reports/`: Evaluation outputs, training artifacts, and dataset reports.

## Core Features

- Image pothole detection with confidence, severity, count, and annotated output.
- Video pothole detection with frame skipping and configurable confidence threshold.
- SQLite-backed inference history and monitoring metrics.
- MLflow experiment tracking for training and evaluation.
- Retraining-readiness workflow for low-confidence and failed predictions.
- Lightweight model registry with staging and production promotion.
- Dockerized backend, dashboard, and MLflow services.

## Quick Start

1. Create `.env` from `.env.example`.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the backend:

```bash
uvicorn app.main:app --reload
```

4. Start the dashboard in a second terminal:

```bash
streamlit run dashboard/app.py
```

5. Open:
- Backend docs: `http://localhost:8000/docs`
- Dashboard: `http://localhost:8501`
- MLflow: `http://localhost:5000` after Docker Compose or local MLflow startup

## API Endpoints

- `GET /health`
- `GET /model/info`
- `POST /predict/image`
- `POST /predict/video`
- `GET /history`
- `GET /monitoring/summary`
- `GET /monitoring/trends`
- `GET /monitoring/low-confidence`

## MLOps Workflow

1. Validate dataset:

```bash
python scripts/validate_dataset.py
```

2. Train model:

```bash
python scripts/train.py --config configs/training.yaml
```

3. Evaluate model:

```bash
python scripts/evaluate.py --model models/production/best.pt --data data/data.yaml
```

4. Register model:

```bash
python scripts/register_model.py --version v1 --dataset-version v1 --model-path models/production/best.pt
```

5. Promote model:

```bash
python scripts/promote_model.py --version v1 --target-status production
```

## Docker

```bash
docker-compose up --build
```

## Testing

```bash
pytest
```

## Documentation

- [MLOps workflow](docs/mlops_workflow.md)
- [Training guide](docs/training_guide.md)
- [Deployment guide](docs/deployment_guide.md)
- [Model registry guide](docs/model_registry_guide.md)
- [Dataset documentation](docs/dataset_documentation.md)
