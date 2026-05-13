from unittest.mock import patch
from uuid import uuid4


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_register_login_and_me(client):
    username = f"auth_user_{uuid4().hex[:8]}"
    register_response = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": "secret123",
            "full_name": "Auth User",
            "role": "client",
        },
    )
    assert register_response.status_code == 200
    login_response = client.post("/api/auth/login", json={"username": username, "password": "secret123"})
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    me_response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_response.status_code == 200
    assert me_response.json()["username"] == username


@patch("app.routes.predict.run_image_inference")
def test_predict_image_success(mock_inference, client, sample_image_bytes):
    mock_inference.return_value = {
        "file_name": "sample.png",
        "total_potholes": 1,
        "detections": [],
        "average_confidence": 0.9,
        "max_severity": "Low",
        "inference_time": 0.1,
        "annotated_image_path": "outputs/annotated_sample.png",
        "model_version": "production-v1",
    }
    response = client.post(
        "/predict/image",
        files={"file": ("sample.png", sample_image_bytes, "image/png")},
    )
    assert response.status_code == 200
    assert response.json()["total_potholes"] == 1


def test_predict_image_invalid_type(client):
    response = client.post(
        "/predict/image",
        files={"file": ("sample.txt", b"not-an-image", "text/plain")},
    )
    assert response.status_code == 400


def test_protected_routes_require_auth(client):
    history_response = client.get("/history")
    model_response = client.get("/model/info")
    assert history_response.status_code == 401
    assert model_response.status_code == 401


def test_history_endpoint_with_auth(client, registered_client_user):
    response = client.get("/history", headers=registered_client_user["headers"])
    assert response.status_code == 200
    assert "items" in response.json()
