from fastapi import FastAPI
from app.schemas.inspection import InspectionEventIn, InspectionResponse
from app.services.alert_engine import ConsecutiveDefectMonitor

app = FastAPI(
    title="Perfume QC Platform API",
    version="0.1.0",
)

# تخزين مؤقت في الذاكرة لعرض السجلات والتنبيهات قبل إضافة قاعدة البيانات
inspection_logs: list[InspectionEventIn] = []
alerts_history: list[dict] = []
defect_monitor = ConsecutiveDefectMonitor(threshold=3)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/inspections", response_model=InspectionResponse)
def ingest_inspection(event: InspectionEventIn) -> InspectionResponse:
    inspection_logs.append(event)
    alert = defect_monitor.process_event(event)

    if alert is not None:
        alerts_history.append(alert.model_dump())

    return InspectionResponse(
        accepted=True,
        bottle_track_id=event.bottle_track_id,
        status=event.status,
        alert=alert,
    )


@app.get("/api/v1/inspections")
def list_inspections(limit: int = 50) -> list[InspectionEventIn]:
    return inspection_logs[-limit:]


@app.get("/api/v1/alerts")
def list_alerts() -> list[dict]:
    return alerts_history