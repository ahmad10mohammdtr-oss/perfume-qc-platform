from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.db import (
    get_alerts,
    get_inspections,
    init_db,
    insert_alert,
    insert_inspection,
)
from app.schemas.inspection import InspectionEventIn
from app.services.alert_engine import ConsecutiveDefectMonitor


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Perfume QC Platform API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

base_dir = Path(__file__).resolve()
project_root = (
    base_dir.parents[2] if base_dir.parent.name == "app" else base_dir.parents[1]
)

defects_dir = project_root / "storage" / "defects"
defects_dir.mkdir(parents=True, exist_ok=True)
app.mount("/defects", StaticFiles(directory=str(defects_dir)), name="defects")

defect_monitor = ConsecutiveDefectMonitor()


def _to_dict(obj: Any) -> dict[str, Any]:
    if isinstance(obj, dict):
        return dict(obj)
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if hasattr(obj, "dict"):
        return obj.dict()
    return dict(vars(obj))


def _evaluate_consecutive_alerts(event_dict: dict[str, Any]) -> dict[str, Any] | None:
    for method_name in ("process_event", "record_inspection", "evaluate", "update"):
        method = getattr(defect_monitor, method_name, None)
        if callable(method):
            result = method(event_dict)
            if result:
                return _to_dict(result)
    return None


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/inspections")
def create_inspection(payload: InspectionEventIn) -> dict[str, Any]:
    event_dict = _to_dict(payload)
    if not event_dict.get("timestamp"):
        event_dict["timestamp"] = datetime.now(timezone.utc).isoformat()

    insert_inspection(event_dict)

    alert_dict = _evaluate_consecutive_alerts(event_dict)
    if alert_dict:
        if not alert_dict.get("created_at"):
            alert_dict["created_at"] = datetime.now(timezone.utc).isoformat()
        insert_alert(alert_dict)

    return {
        "accepted": True,
        "bottle_track_id": event_dict.get("bottle_track_id"),
        "status": event_dict.get("status"),
        "alert": alert_dict,
    }


@app.get("/api/v1/inspections")
def list_inspections(
    limit: int = Query(default=50, ge=1, le=500)
) -> list[dict[str, Any]]:
    return get_inspections(limit=limit)


@app.get("/api/v1/alerts")
def list_alerts(
    limit: int = Query(default=20, ge=1, le=200)
) -> list[dict[str, Any]]:
    return get_alerts(limit=limit)