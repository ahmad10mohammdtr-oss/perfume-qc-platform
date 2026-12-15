from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import cv2
import numpy as np

BBox = Tuple[int, int, int, int]


@dataclass
class FrameMeasurements:
    fill_level_pct: float
    cap_angle_deg: float
    label_angle_deg: float


class OpenCVBottleAnalyzer:
    """
    يستخرج نسبة التعبئة وزوايا ميل الغطاء والملصق من إطار حقيقي عبر OpenCV،
    ويرسم التعليقات البصرية ويحفظ لقطات العيوب عند الحاجة.
    """

    def __init__(self, defects_dir: Path | None = None) -> None:
        # المسار الافتراضي: perfume-qc-platform/storage/defects
        default_dir = Path(__file__).resolve().parents[3] / "storage" / "defects"
        self.defects_dir = defects_dir or default_dir
        self.defects_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _clamp_bbox(frame_shape: Tuple[int, ...], bbox: BBox) -> BBox:
        h, w = frame_shape[:2]
        x1, y1, x2, y2 = bbox
        x1 = max(0, min(w - 2, int(x1)))
        y1 = max(0, min(h - 2, int(y1)))
        x2 = max(x1 + 2, min(w, int(x2)))
        y2 = max(y1 + 2, min(h, int(y2)))
        return x1, y1, x2, y2

    @staticmethod
    def _rect_tilt_angle(contour: np.ndarray) -> float:
        """
        يحسب زاوية الميل بالدرجات ضمن نطاق [-45, 45] اعتماداً على المستطيل المحيط الأدنى.
        """
        rect = cv2.minAreaRect(contour)
        (_, _), (rw, rh), angle = rect
        if rw < 1 or rh < 1:
            return 0.0

        # في OpenCV ترجع minAreaRect زاوية ضمن [-90, 0)؛ نطبعها إلى أقرب محور أفقي
        if rw < rh:
            angle = angle + 90.0
        if angle > 45.0:
            angle -= 90.0
        elif angle < -45.0:
            angle += 90.0
        return round(float(angle), 2)

    def _measure_angle_in_roi(self, roi_bgr: np.ndarray) -> Tuple[float, BBox | None]:
        """
        يكتشف أكبر كفاف هندسي داخل ROI ويعيد زاوية ميله وصندوقه المحلي.
        """
        if roi_bgr.size == 0:
            return 0.0, None

        gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # محاولة العثور على مناطق عالية التباين (الغطاء أو الملصق)
        _, thresh = cv2.threshold(
            blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )
        edges = cv2.Canny(blurred, 50, 150)
        combined = cv2.bitwise_or(thresh, edges)

        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 3))
        closed = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel, iterations=2)

        contours, _ = cv2.findContours(
            closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        if not contours:
            return 0.0, None

        largest = max(contours, key=cv2.contourArea)
        if cv2.contourArea(largest) < 40:
            return 0.0, None

        angle = self._rect_tilt_angle(largest)
        rx, ry, rw, rh = cv2.boundingRect(largest)
        return angle, (rx, ry, rx + rw, ry + rh)

    def _measure_fill_level_pct(self, liquid_roi_bgr: np.ndarray) -> Tuple[float, int | None]:
        """
        يقدّر نسبة ارتفاع السائل داخل منطقة جسم الزجاجة (0% - 100%)
        عبر تحليل الانتقال الرأسي في كثافة البكسل بين السائل والجزء العلوي الفارغ.
        """
        if liquid_roi_bgr.size == 0:
            return 0.0, None

        h, w = liquid_roi_bgr.shape[:2]
        if h < 6 or w < 6:
            return 0.0, None

        gray = cv2.cvtColor(liquid_roi_bgr, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # متوسط شدة الإضاءة لكل صف أفقي
        row_means = np.mean(blurred, axis=1).astype(np.float32)

        # البحث عن أكبر قفزة أو هبوط حاد بين الصفوف المتجاورة (يمثل سطح السائل)
        diffs = np.abs(np.diff(row_means))
        if diffs.size == 0 or float(np.max(diffs)) < 3.0:
            # احتياطي: نسبة المنطقة المظللة/الملونة في الأسفل
            _, mask = cv2.threshold(
                blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
            )
            fill_ratio = float(np.mean(mask > 0))
            pct = round(max(0.0, min(100.0, fill_ratio * 100.0)), 1)
            surface_y = int(h * (1.0 - fill_ratio))
            return pct, surface_y

        surface_y = int(np.argmax(diffs)) + 1
        # في الصور، y=0 هو الأعلى و y=h هو الأسفل؛ ارتفاع السائل من الأسفل = h - surface_y
        liquid_height = max(0, h - surface_y)
        pct = round(max(0.0, min(100.0, (liquid_height / float(h)) * 100.0)), 1)
        return pct, surface_y

    def analyze_bottle(
        self, frame_bgr: np.ndarray, bottle_bbox: BBox
    ) -> Tuple[FrameMeasurements, dict]:
        """
        يحلل الزجاجة داخل `bottle_bbox` ويعيد القياسات + إحداثيات الـ ROI للرسم.
        """
        x1, y1, x2, y2 = self._clamp_bbox(frame_bgr.shape, bottle_bbox)
        bw = x2 - x1
        bh = y2 - y1

        # تقسيم مناطق الاهتمام (ROIs) نسبياً داخل صندوق الزجاجة
        # 1) منطقة الغطاء: أعلى 22% من ارتفاع الزجاجة
        cap_roi_box: BBox = (
            x1 + int(bw * 0.22),
            y1,
            x2 - int(bw * 0.22),
            y1 + max(12, int(bh * 0.22)),
        )
        # 2) منطقة السائل/التعبئة: من 32% إلى 92% من ارتفاع الزجاجة
        liquid_roi_box: BBox = (
            x1 + int(bw * 0.14),
            y1 + int(bh * 0.32),
            x2 - int(bw * 0.14),
            y1 + max(20, int(bh * 0.92)),
        )
        # 3) منطقة الملصق: المنتصف من 42% إلى 76% من ارتفاع الزجاجة
        label_roi_box: BBox = (
            x1 + int(bw * 0.12),
            y1 + int(bh * 0.42),
            x2 - int(bw * 0.12),
            y1 + max(18, int(bh * 0.76)),
        )

        cap_crop = frame_bgr[cap_roi_box[1] : cap_roi_box[3], cap_roi_box[0] : cap_roi_box[2]]
        liquid_crop = frame_bgr[
            liquid_roi_box[1] : liquid_roi_box[3], liquid_roi_box[0] : liquid_roi_box[2]
        ]
        label_crop = frame_bgr[
            label_roi_box[1] : label_roi_box[3], label_roi_box[0] : label_roi_box[2]
        ]

        cap_angle, _ = self._measure_angle_in_roi(cap_crop)
        label_angle, _ = self._measure_angle_in_roi(label_crop)
        fill_pct, local_surface_y = self._measure_fill_level_pct(liquid_crop)

        surface_line_y = (
            liquid_roi_box[1] + local_surface_y if local_surface_y is not None else None
        )

        measurements = FrameMeasurements(
            fill_level_pct=fill_pct,
            cap_angle_deg=cap_angle,
            label_angle_deg=label_angle,
        )

        debug_boxes = {
            "bottle": (x1, y1, x2, y2),
            "cap_roi": cap_roi_box,
            "liquid_roi": liquid_roi_box,
            "label_roi": label_roi_box,
            "surface_line_y": surface_line_y,
        }
        return measurements, debug_boxes

    def save_annotated_snapshot(
        self,
        frame_bgr: np.ndarray,
        debug_boxes: dict,
        measurements: FrameMeasurements,
        status: str,
        defects: list[str],
        filename: str,
    ) -> Path:
        """
        يرسم الصناديق ومستوى السائل وزوايا الميل والعيوب على نسخة من الإطار ويحفظها.
        """
        annotated = frame_bgr.copy()
        x1, y1, x2, y2 = debug_boxes["bottle"]
        cap_roi = debug_boxes["cap_roi"]
        liquid_roi = debug_boxes["liquid_roi"]
        label_roi = debug_boxes["label_roi"]
        surface_y = debug_boxes["surface_line_y"]

        is_passed = status == "PASSED"
        main_color = (80, 220, 100) if is_passed else (60, 60, 245)  # BGR

        # صندوق الزجاجة الرئيسي
        cv2.rectangle(annotated, (x1, y1), (x2, y2), main_color, 2)

        # مناطق ROI الفرعية
        cv2.rectangle(
            annotated, (cap_roi[0], cap_roi[1]), (cap_roi[2], cap_roi[3]), (255, 200, 0), 1
        )
        cv2.rectangle(
            annotated,
            (liquid_roi[0], liquid_roi[1]),
            (liquid_roi[2], liquid_roi[3]),
            (255, 140, 0),
            1,
        )
        cv2.rectangle(
            annotated,
            (label_roi[0], label_roi[1]),
            (label_roi[2], label_roi[3]),
            (0, 220, 255),
            1,
        )

        # خط مستوى السائل المكتشف
        if surface_y is not None:
            cv2.line(
                annotated,
                (liquid_roi[0], surface_y),
                (liquid_roi[2], surface_y),
                (0, 255, 255),
                2,
            )

        # لوحة نصية للمقاييس والعيوب أعلى الزجاجة
        lines = [
            f"{status} | Fill: {measurements.fill_level_pct:.1f}%",
            f"Cap: {measurements.cap_angle_deg:+.1f} deg | Label: {measurements.label_angle_deg:+.1f} deg",
        ]
        if defects:
            lines.append("Defects: " + ", ".join(defects))

        text_y = max(24, y1 - 12 - (len(lines) - 1) * 20)
        for line in lines:
            cv2.putText(
                annotated,
                line,
                (x1, text_y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.52,
                main_color,
                2,
                cv2.LINE_AA,
            )
            text_y += 20

        out_path = self.defects_dir / filename
        cv2.imwrite(str(out_path), annotated)
        return out_path


def create_synthetic_bottle_frame(
    fill_ratio: float = 0.95,
    cap_tilt_deg: float = 0.0,
    label_tilt_deg: float = 0.0,
    width: int = 420,
    height: int = 560,
) -> Tuple[np.ndarray, BBox]:
    """
    مولّد إطار صناعي لاختبار القياسات مباشرة عبر OpenCV
    عند عدم توفر صورة أو فيديو حقيقي بعد.
    """
    canvas = np.full((height, width, 3), (28, 32, 42), dtype=np.uint8)

    bx1, by1, bx2, by2 = 120, 70, 300, 490
    bw = bx2 - bx1
    bh = by2 - by1

    # جسم الزجاجة
    cv2.rectangle(canvas, (bx1, by1 + 60), (bx2, by2), (75, 85, 100), 2)

    # منطقة السائل داخل الزجاجة
    liq_x1 = bx1 + int(bw * 0.14)
    liq_x2 = bx2 - int(bw * 0.14)
    liq_top = by1 + int(bh * 0.32)
    liq_bot = by1 + int(bh * 0.92)
    liq_h = liq_bot - liq_top

    clamped_fill = max(0.0, min(1.0, fill_ratio))
    surface_y = int(liq_bot - clamped_fill * liq_h)

    # الجزء الفارغ أعلى السائل
    cv2.rectangle(canvas, (liq_x1, liq_top), (liq_x2, surface_y), (40, 45, 55), -1)
    # السائل نفسه
    cv2.rectangle(canvas, (liq_x1, surface_y), (liq_x2, liq_bot), (215, 165, 55), -1)

    def draw_tilted_bar(
        cx: int, cy: int, w_bar: int, h_bar: int, angle_deg: float, color: Tuple[int, int, int]
    ) -> None:
        rect = ((float(cx), float(cy)), (float(w_bar), float(h_bar)), float(angle_deg))
        box_pts = cv2.boxPoints(rect)
        box_pts = np.int32(box_pts)
        cv2.fillPoly(canvas, [box_pts], color)

    # الغطاء في الأعلى
    cap_cx = (bx1 + bx2) // 2
    cap_cy = by1 + int(bh * 0.11)
    draw_tilted_bar(cap_cx, cap_cy, int(bw * 0.45), 26, cap_tilt_deg, (235, 240, 245))

    # الملصق في المنتصف
    lbl_cx = (bx1 + bx2) // 2
    lbl_cy = by1 + int(bh * 0.60)
    draw_tilted_bar(lbl_cx, lbl_cy, int(bw * 0.68), 44, label_tilt_deg, (240, 240, 245))

    return canvas, (bx1, by1, bx2, by2)