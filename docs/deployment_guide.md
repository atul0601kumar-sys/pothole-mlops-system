# Deployment Guide

## Local

1. Copy `.env.example` to `.env`.
2. Install dependencies with `pip install -r requirements.txt`.
3. Start the backend with `uvicorn app.main:app --reload`.
4. Start the dashboard with `streamlit run dashboard/app.py`.

## Docker Compose

Run all services together:

```bash
docker-compose up --build
```

Services:

- Backend: port `8000`
- Dashboard: port `8501`
- MLflow UI: port `5000`

## Production Notes

- Put the SQLite database on persistent storage.
- Mount `uploads/`, `outputs/`, `mlruns/`, `reports/`, and `model_registry/` as durable volumes.
- Replace SQLite with PostgreSQL and local artifact storage with object storage when scaling.
