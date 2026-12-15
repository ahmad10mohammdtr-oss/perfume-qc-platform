from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, Tuple

import cv2
import numpy as np

from app.clients.api_client import InspectionAPIClient
from app.vision.opencv_analyzer import (
    BBox,
    OpenCVBottleAnalyzer,
    create_synthetic_bottle_frame,
)

FILL_MIN = 92.0
FILL_MAX = 98.0
CAP_MAX_DEG = 3.0
LABEL_MAX_DEG = 2.5


def evaluate_measurements(
    fill_level_pct: float, cap_angle_deg: float, label_angle_deg: float
) -> Tuple[str, list[str]]:
    defects: list[str] = []

    if fill_level_pct < FILL_MIN:
        defects.append("UNDERFILLED")
    elif fill_level_pct > FILL_MAX:
        defects.append("OVERFILLED")

    if abs(cap_angle_deg) > CAP_MAX_DEG:
        defects.append("MISALIGNED_CAP")

    if abs(label_angle_deg) > LABEL_MAX_DEG:
        defects.append("MISALIGNED_LABEL")

    status = "PASSED" if not defects else "REJECTED"
    return status, defects


def iter_frames_from_source(
    source_path: str | None,
) -> Iterable[Tuple[int, np.ndarray, BBox]]:
    """
    يدعم قراءة صورة واحدة (.jpg/.png) أو فيديو عبر cv2.VideoCapture،
    أو يولّد إطارات اختبار إذا لم يُحدَّد مصدر خارجي.
    """
    if source_path:
        path = Path(source_path)
        ext = path.suffix.lower()

        if ext in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
            frame = cv2.imread(str(path))
            if frame is None:
                raise FileNotFoundError(f"تعذر قراءة الصورة عبر OpenCV: {path}")
            h, w = frame.shape[:2]
            default_bbox: BBox = (
                int(w * 0.25),
                int(h * 0.10),
                int(w * 0.75),
                int(h * 0.90),
            )
            yield 101, frame, default_bbox
            return

        cap = cv2.VideoCapture(0 if source_path == "0" else str(path))
        if not cap.isOpened():
            raise RuntimeError(f"تعذر فتح مصدر الفيديو عبر OpenCV: {source_path}")
        try:
            track_id = 101
            frame_idx = 0
            while True:
                ok, frame = cap.read()
                if not ok or frame is None:
                    break
                frame_idx += 1
                if frame_idx % 5 != 1:
                    continue
                h, w = frame.shape[:2]
                default_bbox: BBox = (
                    int(w * 0.25),
                    int(h * 0.10),
                    int(w * 0.75),
                    int(h * 0.90),
                )
                yield track_id, frame, default_bbox
                track_id += 1
        finally:
            cap.release()
        return

    scenarios = [
        (101, create_synthetic_bottle_frame(fill_ratio=0.95, cap_tilt_deg=0.5, label_tilt_deg=-0.4)),
        (102, create_synthetic_bottle_frame(fill_ratio=0.84, cap_tilt_deg=5.2, label_tilt_deg=0.8)),
        (103, create_synthetic_bottle_frame(fill_ratio=0.82, cap_tilt_deg=0.4, label_tilt_deg=-4.5)),
    ]
    for track_id, (frame, bbox) in scenarios:
        yield track_id, frame, bbox


def run_pipeline() -> None:
    line_id = os.getenv("QC_LINE_ID", "LINE-01")
    batch_id = os.getenv("QC_BATCH_ID", "BATCH-001")
    source_path = os.getenv("QC_SOURCE_PATH")

    analyzer = OpenCVBottleAnalyzer()
    client = InspectionAPIClient()

    for track_id, frame, bbox in iter_frames_from_source(source_path):
        measurements, debug_boxes = analyzer.analyze_bottle(frame, bbox)
        status, defects = evaluate_measurements(
            measurements.fill_level_pct,
            measurements.cap_angle_deg,
            measurements.label_angle_deg,
        )

        snapshot_path: str | None = None
        if defects:
            saved = analyzer.save_annotated_snapshot(
                frame_bgr=frame,
                debug_boxes=debug_boxes,
                measurements=measurements,
                status=status,
                defects=defects,
                filename=f"{batch_id}_track_{track_id}.jpg",
            )
            snapshot_path = str(saved)

        api_response = client.send_inspection(
            batch_id=batch_id,
            bottle_track_id=track_id,
            status=status,
            defects=defects,
            fill_level_pct=measurements.fill_level_pct,
            cap_angle_deg=measurements.cap_angle_deg,
            label_angle_deg=measurements.label_angle_deg,
            line_id=line_id,
            snapshot_path=snapshot_path,
        )

        print(
            {
                "bottle_track_id": track_id,
                "status": status,
                "defects": defects,
                "measurements": {
                    "fill_level_pct": measurements.fill_level_pct,
                    "cap_angle_deg": measurements.cap_angle_deg,
                    "label_angle_deg": measurements.label_angle_deg,
                },
                "snapshot_path": snapshot_path,
                "api_response": api_response,
            }
        )


if __name__ == "__main__":
    run_pipeline()