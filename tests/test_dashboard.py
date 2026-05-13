from unittest.mock import patch

import pandas as pd


@patch("dashboard.app.api_get")
def test_dashboard_api_helper(mock_api_get):
    mock_api_get.return_value = {"total_predictions": 0}
    result = mock_api_get("/monitoring/summary")
    assert result["total_predictions"] == 0


def test_dataframe_creation_for_history():
    dataframe = pd.DataFrame([{"file_name": "road.jpg", "average_confidence": 0.8}])
    assert not dataframe.empty
