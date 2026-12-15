from pathlib import Path
import numpy as np

from app.evaluators.defect_evaluator import DefectEvaluator, InspectionInput
from app.evaluators.snapshot_saver import DefectSnapshotSaver
from app.trackers.roi_tracker import InspectionROI


def main() -> None:
    roi = InspectionROI(x_min=200, y_min=50, x_max=800, y_max=650, trigger_x=500)
    evaluator = DefectEvaluator()

    # الوصول إلى storage/defects من داخل مجلد vision-engine
    defects_dir = Path(__file__).resolve().parents[2] / "storage" / "defects"
    snapshot_saver = DefectSnapshotSaver(output_dir=defects_dir)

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
                # إطار تجريبي (720x1280x3) لحين ربط مصدر الفيديو أو الكاميرا
                dummy_frame = np.full((720, 1280, 3), 235, dtype=np.uint8)
                snapshot_path = snapshot_saver.save_annotated_snapshot(
                    frame=dummy_frame,
                    batch_id=batch_id,
                    track_id=track_id,
                    bbox=bbox,
                    defects=decision.defects,
                )

            print(
                {
                    "bottle_track_id": track_id,
                    "status": decision.status,
                    "defects": decision.defects,
                    "snapshot_path": snapshot_path,
                }
            )


if __name__ == "__main__":
    main()