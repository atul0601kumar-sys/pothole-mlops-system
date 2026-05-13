from io import BytesIO
import os
import time

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
import streamlit.components.v1 as components

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Pothole MLOps Dashboard",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def api_get(path: str, params: dict | None = None):
    response = requests.get(f"{API_BASE_URL}{path}", params=params, headers=_auth_headers(), timeout=60)
    response.raise_for_status()
    return response.json()


def api_post_file(path: str, file_bytes: bytes, file_name: str, mime_type: str, data: dict | None = None):
    files = {"file": (file_name, BytesIO(file_bytes), mime_type)}
    response = requests.post(f"{API_BASE_URL}{path}", files=files, data=data or {}, headers=_auth_headers(), timeout=600)
    response.raise_for_status()
    return response.json()


def api_post_json(path: str, payload: dict):
    response = requests.post(f"{API_BASE_URL}{path}", json=payload, headers=_auth_headers(), timeout=60)
    response.raise_for_status()
    return response.json()


def _auth_headers() -> dict:
    token = st.session_state.get("auth_token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def render_auth_sidebar():
    if "auth_token" not in st.session_state:
        st.session_state.auth_token = None
    if "current_user" not in st.session_state:
        st.session_state.current_user = None
    st.sidebar.subheader("Authentication")
    if st.session_state.auth_token and st.session_state.current_user:
        st.sidebar.success(f"{st.session_state.current_user['username']} ({st.session_state.current_user['role']})")
        if st.sidebar.button("Logout"):
            st.session_state.auth_token = None
            st.session_state.current_user = None
            st.rerun()
        return

    auth_mode = st.sidebar.radio("Access", ["Login", "Register"], key="auth_mode")
    username = st.sidebar.text_input("Username", key="auth_username")
    password = st.sidebar.text_input("Password", type="password", key="auth_password")
    if auth_mode == "Register":
        email = st.sidebar.text_input("Email", key="auth_email")
        full_name = st.sidebar.text_input("Full Name", key="auth_full_name")
        role = st.sidebar.selectbox("Role", ["client", "viewer", "inspector", "admin"], key="auth_role")
        if st.sidebar.button("Register"):
            try:
                response = api_post_json(
                    "/api/auth/register",
                    {
                        "username": username,
                        "email": email,
                        "password": password,
                        "full_name": full_name or None,
                        "role": role,
                    },
                )
                st.session_state.auth_token = response["access_token"]
                st.session_state.current_user = response["user"]
                st.rerun()
            except requests.HTTPError as exc:
                st.sidebar.error(_http_error_message(exc))
    else:
        if st.sidebar.button("Login"):
            try:
                response = api_post_json("/api/auth/login", {"username": username, "password": password})
                st.session_state.auth_token = response["access_token"]
                st.session_state.current_user = response["user"]
                st.rerun()
            except requests.HTTPError as exc:
                st.sidebar.error(_http_error_message(exc))


def _http_error_message(exc: requests.HTTPError) -> str:
    try:
        payload = exc.response.json()
        return payload.get("detail", str(exc))
    except Exception:
        return str(exc)


def require_dashboard_auth(roles: list[str]) -> bool:
    user = st.session_state.get("current_user")
    if not user or not st.session_state.get("auth_token"):
        st.warning("Please log in to access this page.")
        return False
    if user.get("role") not in roles:
        st.error("You do not have permission to access this page.")
        return False
    return True


def render_geolocation_button(prefix: str):
    button_id = f"{prefix}_geo_btn"
    components.html(
        f"""
        <button id="{button_id}" style="padding:0.45rem 0.8rem;border:none;border-radius:8px;background:#1f77b4;color:white;cursor:pointer;">
            Use my current location
        </button>
        <p style="font-size:12px;color:#666;margin-top:6px;">Uses browser geolocation and reloads the page with coordinates.</p>
        <script>
        const btn = document.getElementById("{button_id}");
        btn.onclick = () => {{
            if (!navigator.geolocation) {{
                alert("Browser geolocation is not supported.");
                return;
            }}
            navigator.geolocation.getCurrentPosition((position) => {{
                const url = new URL(window.parent.location.href);
                url.searchParams.set("{prefix}_geo_lat", position.coords.latitude.toFixed(7));
                url.searchParams.set("{prefix}_geo_lon", position.coords.longitude.toFixed(7));
                url.searchParams.set("{prefix}_geo_source", "browser_geolocation");
                window.parent.location.href = url.toString();
            }}, () => alert("Unable to fetch your current location."));
        }};
        </script>
        """,
        height=70,
    )


def render_location_inputs(prefix: str) -> dict:
    st.subheader("Optional Location Metadata")
    query_params = st.query_params
    default_lat = query_params.get(f"{prefix}_geo_lat", "")
    default_lon = query_params.get(f"{prefix}_geo_lon", "")
    default_source = query_params.get(f"{prefix}_geo_source", "")
    render_geolocation_button(prefix)
    row1 = st.columns(2)
    row2 = st.columns(2)
    row3 = st.columns(2)
    row4 = st.columns(2)
    latitude = row1[0].text_input("Latitude", key=f"{prefix}_latitude", placeholder="e.g. 28.6139", value=default_lat)
    longitude = row1[1].text_input("Longitude", key=f"{prefix}_longitude", placeholder="e.g. 77.2090", value=default_lon)
    road_name = row2[0].text_input("Road Name", key=f"{prefix}_road_name", placeholder="e.g. MG Road")
    area_name = row2[1].text_input("Area Name", key=f"{prefix}_area_name", placeholder="e.g. Sector 18")
    city = row3[0].text_input("City", key=f"{prefix}_city", placeholder="e.g. Noida")
    state = row3[1].text_input("State", key=f"{prefix}_state", placeholder="e.g. Uttar Pradesh")
    pincode = row4[0].text_input("Pincode", key=f"{prefix}_pincode", placeholder="e.g. 201301")
    country = row4[1].text_input("Country", key=f"{prefix}_country", placeholder="e.g. India")

    payload = {
        "road_name": road_name.strip() or None,
        "area_name": area_name.strip() or None,
        "city": city.strip() or None,
        "state": state.strip() or None,
        "pincode": pincode.strip() or None,
        "country": country.strip() or None,
    }
    if latitude.strip():
        payload["latitude"] = latitude.strip()
    if longitude.strip():
        payload["longitude"] = longitude.strip()
    if default_source and payload.get("latitude") and payload.get("longitude"):
        payload["location_source"] = default_source
    return payload


def render_location_summary(location: dict | None, location_status: str = "not_found", location_source: str = "unknown"):
    if location_status == "found" and location_source == "exif":
        st.success("Location extracted from image metadata.")
    elif location_status == "found" and location_source == "video_metadata":
        st.success("Location extracted from video metadata.")
    elif location_status == "found" and location_source == "browser_geolocation":
        st.success("Location captured from browser geolocation.")
    elif location_status == "not_found":
        st.warning("No GPS metadata found. Please enter location manually.")
    if not location:
        return
    cleaned = {key: value for key, value in location.items() if value not in (None, "", [])}
    if not cleaned:
        return
    st.subheader("Location Metadata")
    st.json(cleaned)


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
    if not require_dashboard_auth(["admin", "inspector", "viewer"]):
        return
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
    location_payload = render_location_inputs("image")
    if uploaded:
        left, right = st.columns(2)
        left.image(uploaded.getvalue(), caption="Input Image", use_container_width=True)
        if st.button("Run Image Detection", type="primary"):
            with st.spinner("Running pothole detection on the uploaded image..."):
                result = api_post_file("/predict/image", uploaded.getvalue(), uploaded.name, uploaded.type, data=location_payload)
            right.image(result["annotated_image_path"], caption="Annotated Output", use_container_width=True)
            st.success("Inference complete.")
            metric_cols = st.columns(4)
            metric_cols[0].metric("Potholes", result["total_potholes"])
            metric_cols[1].metric("Avg Confidence", result["average_confidence"])
            metric_cols[2].metric("Severity", result["max_severity"])
            metric_cols[3].metric("Inference Time", f"{result['inference_time']}s")
            render_location_summary(result.get("location"), result.get("location_status", "not_found"), result.get("location_source", "unknown"))
            st.dataframe(pd.DataFrame(result["detections"]), use_container_width=True)


def render_video_page():
    st.title("Video Detection")
    col1, col2 = st.columns([2, 1])
    uploaded = col1.file_uploader("Upload road video", type=["mp4", "mov", "avi"])
    confidence_threshold = col2.slider("Confidence Threshold", 0.0, 1.0, 0.25, 0.05)
    frame_skip = col2.number_input("Frame Skip", min_value=1, max_value=20, value=3)
    location_payload = render_location_inputs("video")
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
                data={
                    "confidence_threshold": confidence_threshold,
                    "frame_skip": frame_skip,
                    **location_payload,
                },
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
            render_location_summary(result.get("location"), result.get("location_status", "not_found"), result.get("location_source", "unknown"))
        elif status["status"] == "failed":
            st.error(status.get("error") or "Video processing failed.")
        else:
            time.sleep(2)
            st.rerun()


def render_history_page():
    if not require_dashboard_auth(["admin", "inspector", "viewer", "client"]):
        return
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
    if not require_dashboard_auth(["admin", "inspector", "viewer"]):
        return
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
    render_auth_sidebar()
    selected_page = st.sidebar.radio("Go to", list(pages.keys()))
    pages[selected_page]()


if __name__ == "__main__":
    main()
