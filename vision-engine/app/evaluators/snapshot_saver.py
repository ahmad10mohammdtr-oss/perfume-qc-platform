from pathlib import Path
import cv2
import numpy as np


class DefectSnapshotSaver:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save_annotated_snapshot(
        self,
        frame: np.ndarray,
        batch_id: str,
        track_id: int,
        bbox: tuple[int, int, int, int],
        defects: list[str],
    ) -> str:
        annotated = frame.copy()
        x1, y1, x2, y2 = bbox

        # رسم مستطيل أحمر حول الزجاجة المرفوضة
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 0, 255), 2)

        label_text = f"ID:{track_id} | " + ", ".join(defects)
        text_y = max(y1 - 10, 20)
        cv2.putText(
            annotated,
            label_text,
            (x1, text_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 0, 255),
            2,
        )

        filename = f"{batch_id}_track_{track_id}.jpg"
        file_path = self.output_dir / filename
        cv2.imwrite(str(file_path), annotated)
        return str(file_path)