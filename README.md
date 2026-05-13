# Pothole MLOps System

Professional basic-to-moderate pothole detection platform built with FastAPI, Next.js, YOLO, SQLite, MLflow, and Docker. It supports image and video inference, annotated outputs, experiment tracking, inference history, lightweight model registry, retraining candidate collection, and a monitoring dashboard.

## Architecture

- `app/`: FastAPI backend, inference services, database access, API routes, logging, and shared utilities.
- `dashboard/`: Streamlit dashboard for operations, history, and monitoring views.
- `frontend/`: Next.js + Tailwind frontend for a modern responsive operator console.
- `scripts/`: Training, evaluation, dataset validation, model registration, promotion, and export workflows.
- `data/`: DVC-ready dataset structure and retraining candidate storage.
- `models/`: Production, staging, and archive model folders.
- `model_registry/`: Lightweight JSON registry for staged and promoted models.
- `reports/`: Evaluation outputs, training artifacts, and dataset reports.

## Core Features

- Image pothole detection with confidence, severity, count, and annotated output.
- Video pothole detection with frame skipping and configurable confidence threshold.
- Advanced location support with EXIF/video GPS extraction, reverse geocoding, duplicate-location grouping, and GeoJSON map output.
- SQLite-backed inference history and monitoring metrics.
- MLflow experiment tracking for training and evaluation.
- Retraining-readiness workflow for low-confidence and failed predictions.
- Lightweight model registry with staging and production promotion.
- Dockerized backend and frontend services with persistent SQLite, uploads, outputs, reports, and MLflow volumes.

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

5. Start the Next.js frontend in a third terminal:

```bash
cd frontend
cp .env.local.example .env.local
npm install
npm run dev
```

5. Open:
- Backend docs: `http://localhost:8000/docs`
- Next.js frontend: `http://localhost:3000`
- MLflow artifacts are written into `mlruns/`

## API Endpoints

- `GET /health`
- `GET /model/info`
- `POST /predict/image`
- `POST /predict/video`
- `GET /history`
- `GET /monitoring/summary`
- `GET /monitoring/trends`
- `GET /monitoring/low-confidence`
- `GET /api/map/detections`

## Location Privacy

- Exact GPS should be treated as sensitive operational data.
- By default, public map output masks coordinates unless exact access is explicitly authorized.
- Reverse geocoding can store address-level fields such as road, area, city, state, country, and pincode.
- Review [location privacy guidance](docs/location_privacy.md) before publishing production data.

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

1. Create `.env` from `.env.example`.
2. Start the stack:

```bash
docker compose up --build
```

3. Open:
- Frontend: `http://localhost:3000`
- Backend docs: `http://localhost:8000/docs`

Docker deployment notes:
- The backend runs on the internal Docker network and is exposed on `localhost:8000`.
- The frontend is built with `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`, so browser requests reach the backend correctly from your host machine.
- SQLite is persisted in a named Docker volume instead of a separate database server.
- `uploads/`, `outputs/`, `reports/`, `logs/`, and `mlruns/` are mounted as persistent named volumes.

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
- [Location privacy](docs/location_privacy.md)
