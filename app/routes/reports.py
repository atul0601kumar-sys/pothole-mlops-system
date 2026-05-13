from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pandas as pd
from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import ReportRecord, get_db
from app.schemas import ReportGenerateResponse, ReportHistoryItem, ReportPreviewSummary
from app.services.auth_service import get_current_user, require_roles
from app.services.history_service import get_history_records

router = APIRouter(prefix="/api/reports", tags=["reports"], dependencies=[Depends(require_roles("admin", "inspector", "viewer", "client"))])


def _filtered_records(
    db: Session,
    severity: str | None,
    project_id: int | None,
    date_from: str | None,
    date_to: str | None,
):
    return get_history_records(
        db,
        severity=severity,
        project_id=project_id,
        date_from=date_from,
        date_to=date_to,
    )


def _preview_payload(records) -> dict:
    total_records = len(records)
    total_detections = sum(item.total_detections or 0 for item in records)
    average_confidence = sum(item.average_confidence or 0 for item in records) / total_records if total_records else 0.0
    high_severity = sum((item.total_detections or 0) for item in records if item.severity_summary == "High")
    medium_severity = sum((item.total_detections or 0) for item in records if item.severity_summary == "Medium")
    low_severity = sum((item.total_detections or 0) for item in records if item.severity_summary == "Low")
    critical_open = sum(
        (item.total_detections or 0)
        for item in records
        if item.severity_summary == "High" and (item.workflow_status or "detected") not in {"repaired", "rejected"}
    )
    return {
        "total_records": total_records,
        "total_detections": total_detections,
        "average_confidence": round(float(average_confidence), 4),
        "high_severity": high_severity,
        "medium_severity": medium_severity,
        "low_severity": low_severity,
        "critical_open": critical_open,
    }


def _records_dataframe(records) -> pd.DataFrame:
    rows = [
        {
            "id": item.id,
            "file_name": item.file_name,
            "input_type": item.input_type,
            "project_id": item.project_id,
            "road_name": item.road_name,
            "area_name": item.area_name,
            "severity": item.severity_summary,
            "repair_status": item.workflow_status,
            "total_detections": item.total_detections,
            "average_confidence": item.average_confidence,
            "inference_time": item.inference_time,
            "created_at": item.created_at.isoformat(),
        }
        for item in records
    ]
    return pd.DataFrame(rows)


def _generate_pdf(file_path: Path, preview: dict, dataframe: pd.DataFrame) -> None:
    pdf = canvas.Canvas(str(file_path), pagesize=A4)
    width, height = A4
    y = height - 40
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(40, y, "Pothole Detection Report")
    y -= 28
    pdf.setFont("Helvetica", 10)
    pdf.drawString(40, y, f"Generated: {datetime.utcnow().isoformat()} UTC")
    y -= 20
    for label, value in [
        ("Total Records", preview["total_records"]),
        ("Total Detections", preview["total_detections"]),
        ("Average Confidence", f'{preview["average_confidence"]:.2f}'),
        ("High Severity", preview["high_severity"]),
        ("Medium Severity", preview["medium_severity"]),
        ("Low Severity", preview["low_severity"]),
        ("Critical Open", preview["critical_open"]),
    ]:
        pdf.drawString(40, y, f"{label}: {value}")
        y -= 16

    y -= 10
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(40, y, "Recent Detections")
    y -= 18
    pdf.setFont("Helvetica", 9)
    for _, row in dataframe.head(18).iterrows():
        line = f'{row["file_name"]} | {row["severity"]} | conf {row["average_confidence"]:.2f} | {row["repair_status"]}'
        pdf.drawString(40, y, line[:110])
        y -= 14
        if y < 50:
            pdf.showPage()
            y = height - 40
            pdf.setFont("Helvetica", 9)
    pdf.save()


@router.get("/preview", response_model=ReportPreviewSummary)
def preview_report(
    severity: str | None = None,
    project_id: int | None = Query(default=None, ge=1),
    date_from: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    date_to: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    db: Session = Depends(get_db),
):
    records = _filtered_records(db, severity=severity, project_id=project_id, date_from=date_from, date_to=date_to)
    return _preview_payload(records)


@router.get("/history", response_model=list[ReportHistoryItem])
def report_history(db: Session = Depends(get_db)):
    return db.query(ReportRecord).order_by(ReportRecord.created_at.desc()).all()


@router.post("/generate", response_model=ReportGenerateResponse)
def generate_report(
    report_format: str = Query(..., pattern="^(pdf|csv|excel)$"),
    severity: str | None = None,
    project_id: int | None = Query(default=None, ge=1),
    date_from: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    date_to: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    settings = get_settings()
    records = _filtered_records(db, severity=severity, project_id=project_id, date_from=date_from, date_to=date_to)
    preview = _preview_payload(records)
    dataframe = _records_dataframe(records)

    suffix = "xlsx" if report_format == "excel" else report_format
    file_name = f"report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:8]}.{suffix}"
    file_path = Path(settings.reports_dir) / file_name

    if report_format == "csv":
        dataframe.to_csv(file_path, index=False)
    elif report_format == "excel":
        dataframe.to_excel(file_path, index=False)
    else:
        _generate_pdf(file_path, preview, dataframe)

    record = ReportRecord(
        file_name=file_name,
        report_format=report_format,
        file_path=str(file_path),
        severity=severity,
        project_id=project_id,
        date_from=date_from,
        date_to=date_to,
        total_records=preview["total_records"],
        generated_by=current_user.username,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "id": record.id,
        "file_name": record.file_name,
        "report_format": record.report_format,
        "download_url": f"/api/reports/download/{record.id}",
        "total_records": record.total_records,
        "created_at": record.created_at,
    }


@router.get("/download/{report_id}")
def download_report(report_id: int, db: Session = Depends(get_db)):
    report = db.query(ReportRecord).filter(ReportRecord.id == report_id).first()
    if not report:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(path=report.file_path, filename=report.file_name)
