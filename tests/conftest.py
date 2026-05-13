from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def registered_client_user(client):
    unique = uuid4().hex[:8]
    payload = {
        "username": f"client_{unique}",
        "email": f"client_{unique}@example.com",
        "password": "secret123",
        "full_name": "Client User",
        "role": "client",
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 200
    body = response.json()
    return {
        "username": payload["username"],
        "password": payload["password"],
        "token": body["access_token"],
        "headers": {"Authorization": f"Bearer {body['access_token']}"},
    }


@pytest.fixture
def sample_image_bytes():
    return (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDAT\x08\xd7c\xf8\xff\xff?"
        b"\x00\x05\xfe\x02\xfeA\xa6\x9d\xa3\x00\x00\x00\x00IEND\xaeB`\x82"
    )
