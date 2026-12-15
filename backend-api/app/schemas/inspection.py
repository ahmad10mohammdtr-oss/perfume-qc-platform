from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class Measurements(BaseModel):
    fill_level_pct: float = Field(..., ge=0.0, le=120.0)
    cap_angle_deg: float
    label_angle_deg: float


class InspectionEventIn(BaseModel):
    line_id: str = Field(..., min_length=1)
    batch_id: str = Field(..., min_length=1)
    bottle_track_id: int = Field(..., ge=1)
    status: Literal["PASSED", "REJECTED"]
    defects: list[str] = Field(default_factory=list)
    measurements: Measurements
    snapshot_path: str | None = None
    timestamp: datetime


class AlertPayload(BaseModel):
    alert_type: Literal["CONSECUTIVE_DEFECT"]
    severity: Literal["CRITICAL"]
    defect_code: str
    streak_count: int
    line_id: str
    batch_id: str
    message: str


class InspectionResponse(BaseModel):
    accepted: bool
    bottle_track_id: int
    status: str
    alert: AlertPayload | None = None