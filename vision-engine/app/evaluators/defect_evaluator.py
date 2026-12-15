from dataclasses import dataclass


@dataclass
class InspectionInput:
    fill_level_pct: float
    cap_present: bool
    cap_angle_deg: float
    label_present: bool
    label_angle_deg: float


@dataclass
class InspectionDecision:
    status: str
    defects: list[str]


class DefectEvaluator:
    # عتبات القبول والرفض المعتمدة في وثيقة المتطلبات
    MIN_FILL_PCT = 92.0
    MAX_FILL_PCT = 98.0
    MAX_CAP_ANGLE_DEG = 3.0
    MAX_LABEL_ANGLE_DEG = 2.5

    def evaluate(self, sample: InspectionInput) -> InspectionDecision:
        defects: list[str] = []

        # 1. فحص مستوى التعبئة
        if sample.fill_level_pct < self.MIN_FILL_PCT:
            defects.append("UNDERFILLED")
        elif sample.fill_level_pct > self.MAX_FILL_PCT:
            defects.append("OVERFILLED")

        # 2. فحص وجود الغطاء واستقامته
        if not sample.cap_present:
            defects.append("MISSING_CAP")
        elif abs(sample.cap_angle_deg) > self.MAX_CAP_ANGLE_DEG:
            defects.append("MISALIGNED_CAP")

        # 3. فحص وجود الملصق واستقامته
        if not sample.label_present:
            defects.append("MISSING_LABEL")
        elif abs(sample.label_angle_deg) > self.MAX_LABEL_ANGLE_DEG:
            defects.append("SKEWED_LABEL")

        status = "REJECTED" if defects else "PASSED"
        return InspectionDecision(status=status, defects=defects)