from unittest.mock import patch


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_model_info_endpoint(client):
    response = client.get("/model/info")
    assert response.status_code == 200
    assert "model_path" in response.json()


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


def test_history_endpoint(client):
    response = client.get("/history")
    assert response.status_code == 200
    assert "items" in response.json()
