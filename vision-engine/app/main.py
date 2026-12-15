from pathlib import Path
import numpy as np

from app.clients.api_client import InspectionAPIClient
from app.evaluators.defect_evaluator import DefectEvaluator, InspectionInput
from app.evaluators.snapshot_saver import DefectSnapshotSaver
from app.trackers.roi_tracker import InspectionROI


def main() -> None:
    roi = InspectionROI(x_min=200, y_min=50, x_max=800, y_max=650, trigger_x=500)
    evaluator = DefectEvaluator()
    api_client = InspectionAPIClient(base_url="http://127.0.0.1:8000")

    defects_dir = Path(__file__).resolve().parents[2] / "storage" / "defects"
    snapshot_saver = DefectSnapshotSaver(output_dir=defects_dir)

    line_id = "LINE-01"
    batch_id = "BATCH-001"

    frames = [
        (
            101,
            502.0,
            300.0,
            (460, 150, 540, 450),
            InspectionInput(
                fill_level_pct=95.2,
                cap_present=True,
                cap_angle_deg=1.1,
                label_present=True,
                label_angle_deg=0.8,
            ),
        ),
        (
            102,
            510.0,
            300.0,
            (470, 150, 550, 450),
            InspectionInput(
                fill_level_pct=89.5,
                cap_present=True,
                cap_angle_deg=4.5,
                label_present=True,
                label_angle_deg=1.0,
            ),
        ),
    ]

    for track_id, cx, cy, bbox, sample in frames:
        if roi.should_inspect(track_id=track_id, cx=cx, cy=cy):
            decision = evaluator.evaluate(sample)
            snapshot_path = None

            if decision.status == "REJECTED":
                dummy_frame = np.full((720, 1280, 3), 235, dtype=np.uint8)
                snapshot_path = snapshot_saver.save_annotated_snapshot(
                    frame=dummy_frame,
                    batch_id=batch_id,
                    track_id=track_id,
                    bbox=bbox,
                    defects=decision.defects,
                )

            api_res = api_client.send_inspection(
                line_id=line_id,
                batch_id=batch_id,
                bottle_track_id=track_id,
                status=decision.status,
                defects=decision.defects,
                fill_level_pct=sample.fill_level_pct,
                cap_angle_deg=sample.cap_angle_deg,
                label_angle_deg=sample.label_angle_deg,
                snapshot_path=snapshot_path,
            )

            print(
                {
                    "bottle_track_id": track_id,
                    "status": decision.status,
                    "defects": decision.defects,
                    "snapshot_path": snapshot_path,
                    "api_response": api_res,
                }
            )


if __name__ == "__main__":
    main()