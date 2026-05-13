from io import BytesIO
import os
import time

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Pothole MLOps Dashboard",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def api_get(path: str, params: dict | None = None):
    response = requests.get(f"{API_BASE_URL}{path}", params=params, timeout=60)
    response.raise_for_status()
    return response.json()


def api_post_file(path: str, file_bytes: bytes, file_name: str, mime_type: str, data: dict | None = None):
    files = {"file": (file_name, BytesIO(file_bytes), mime_type)}
    response = requests.post(f"{API_BASE_URL}{path}", files=files, data=data or {}, timeout=600)
    response.raise_for_status()
    return response.json()


def render_metric_cards(summary: dict):
    columns = st.columns(6)
    metrics = [
        ("Total Predictions", summary.get("total_predictions", 0)),
        ("Images", summary.get("images_processed", 0)),
        ("Videos", summary.get("videos_processed", 0)),
        ("Potholes", summary.get("potholes_detected", 0)),
        ("Avg Confidence", round(summary.get("average_confidence", 0.0), 3)),
        ("Avg Inference Time", f"{summary.get('average_inference_time', 0.0):.3f}s"),
    ]
    for column, (label, value) in zip(columns, metrics):
        column.metric(label, value)


def render_home():
    st.title("Pothole Detection Platform")
    st.caption("Operational dashboard for inference, monitoring, and model lifecycle visibility.")
    summary = api_get("/monitoring/summary")
    render_metric_cards(summary)

    trend_data = pd.DataFrame(api_get("/monitoring/trends"))
    if not trend_data.empty:
        left, right = st.columns(2)
        left.plotly_chart(
            px.line(trend_data, x="date", y="total_predictions", title="Inference Trend"),
            use_container_width=True,
        )
        right.plotly_chart(
            px.line(trend_data, x="date", y="average_confidence", title="Average Confidence Trend"),
            use_container_width=True,
        )

    st.subheader("Platform Snapshot")
    snapshot_cols = st.columns(3)
    snapshot_cols[0].metric("Low-confidence Predictions", summary.get("low_confidence_predictions", 0))
    snapshot_cols[1].metric("Failed Predictions", summary.get("failed_predictions", 0))
    snapshot_cols[2].metric("Model Version", summary.get("model_version", "unknown"))


def render_image_page():
    st.title("Image Detection")
    uploaded = st.file_uploader("Upload road image", type=["jpg", "jpeg", "png"])
    if uploaded:
        left, right = st.columns(2)
        left.image(uploaded.getvalue(), caption="Input Image", use_container_width=True)
        if st.button("Run Image Detection", type="primary"):
            with st.spinner("Running pothole detection on the uploaded image..."):
                result = api_post_file("/predict/image", uploaded.getvalue(), uploaded.name, uploaded.type)
            right.image(result["annotated_image_path"], caption="Annotated Output", use_container_width=True)
            st.success("Inference complete.")
            metric_cols = st.columns(4)
            metric_cols[0].metric("Potholes", result["total_potholes"])
            metric_cols[1].metric("Avg Confidence", result["average_confidence"])
            metric_cols[2].metric("Severity", result["max_severity"])
            metric_cols[3].metric("Inference Time", f"{result['inference_time']}s")
            st.dataframe(pd.DataFrame(result["detections"]), use_container_width=True)


def render_video_page():
    st.title("Video Detection")
    col1, col2 = st.columns([2, 1])
    uploaded = col1.file_uploader("Upload road video", type=["mp4", "mov", "avi"])
    confidence_threshold = col2.slider("Confidence Threshold", 0.0, 1.0, 0.25, 0.05)
    frame_skip = col2.number_input("Frame Skip", min_value=1, max_value=20, value=3)
    st.caption("Upload starts pothole detection immediately. The page keeps updating with the latest annotated frame while the final video is being prepared.")

    if "video_live_job" not in st.session_state:
        st.session_state.video_live_job = None
    if "video_live_file" not in st.session_state:
        st.session_state.video_live_file = None

    if uploaded and st.session_state.video_live_file != uploaded.name:
        with st.spinner("Uploading video and starting live pothole detection..."):
            job = api_post_file(
                "/predict/video/live",
                uploaded.getvalue(),
                uploaded.name,
                uploaded.type,
                data={"confidence_threshold": confidence_threshold, "frame_skip": frame_skip},
            )
        st.session_state.video_live_job = job["job_id"]
        st.session_state.video_live_file = uploaded.name
        st.rerun()

    job_id = st.session_state.video_live_job
    if job_id:
        status = api_get(f"/predict/video/live/{job_id}")
        st.subheader("Live Processing Status")
        st.progress(min(max(status["progress_percent"] / 100.0, 0.0), 1.0), text=f"{status['status'].title()} - {status['progress_percent']}%")
        metric_cols = st.columns(5)
        metric_cols[0].metric("Peak Live Potholes", status["peak_potholes"])
        metric_cols[1].metric("Avg Confidence", status["average_confidence"])
        metric_cols[2].metric("Frames Processed", status["frames_processed"])
        metric_cols[3].metric("Frames With Potholes", status["frames_with_detections"])
        metric_cols[4].metric("Total Frames", status["total_frames"])
        if status.get("current_frame_path"):
            st.image(status["current_frame_path"], caption="Current Annotated Frame", use_container_width=True)

        if status["status"] == "completed" and status.get("result"):
            result = status["result"]
            st.success("Video processing complete.")
            st.video(result["output_video_path"])
            st.caption("Playback keeps the original timing by default, so the processed video stays natural. Increase frame skip only if you want faster processing.")
        elif status["status"] == "failed":
            st.error(status.get("error") or "Video processing failed.")
        else:
            time.sleep(2)
            st.rerun()


def render_history_page():
    st.title("Inference History")
    filter_cols = st.columns(4)
    date_from = filter_cols[0].text_input("From Date", placeholder="YYYY-MM-DD")
    date_to = filter_cols[1].text_input("To Date", placeholder="YYYY-MM-DD")
    severity = filter_cols[2].selectbox("Severity", ["", "Low", "Medium", "High", "N/A"])
    search = filter_cols[3].text_input("Filename Search")

    params = {"limit": 200}
    if date_from:
        params["date_from"] = date_from
    if date_to:
        params["date_to"] = date_to
    if severity:
        params["severity"] = severity
    if search:
        params["search"] = search

    response = api_get("/history", params=params)
    dataframe = pd.DataFrame(response["items"])
    st.dataframe(dataframe, use_container_width=True)
    st.caption(f"Showing {response['total']} records")


def render_monitoring_page():
    st.title("Monitoring")
    summary = api_get("/monitoring/summary")
    render_metric_cards(summary)

    trend_data = pd.DataFrame(api_get("/monitoring/trends"))
    low_confidence = pd.DataFrame(api_get("/monitoring/low-confidence")["items"])

    if not trend_data.empty:
        chart_cols = st.columns(3)
        chart_cols[0].plotly_chart(
            px.bar(trend_data, x="date", y="total_predictions", title="Daily Predictions"),
            use_container_width=True,
        )
        chart_cols[1].plotly_chart(
            px.line(trend_data, x="date", y="average_confidence", title="Average Confidence"),
            use_container_width=True,
        )
        chart_cols[2].plotly_chart(
            px.line(trend_data, x="date", y="average_inference_time", title="Inference Time"),
            use_container_width=True,
        )

    st.subheader("Low-confidence Detections")
    if not low_confidence.empty:
        selected_columns = [
            "file_name",
            "input_type",
            "total_detections",
            "average_confidence",
            "inference_time",
            "model_version",
            "created_at",
        ]
        available_columns = [column for column in selected_columns if column in low_confidence.columns]
        st.dataframe(low_confidence[available_columns], use_container_width=True)
    else:
        st.info("No low-confidence image or video detections found.")


def main():
    pages = {
        "Home": render_home,
        "Image Detection": render_image_page,
        "Video Detection": render_video_page,
        "Inference History": render_history_page,
        "Monitoring": render_monitoring_page,
    }
    st.sidebar.title("Navigation")
    selected_page = st.sidebar.radio("Go to", list(pages.keys()))
    pages[selected_page]()


if __name__ == "__main__":
    main()
