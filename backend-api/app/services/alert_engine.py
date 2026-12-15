from app.schemas.inspection import AlertPayload, InspectionEventIn


class ConsecutiveDefectMonitor:
    def __init__(self, threshold: int = 3) -> None:
        self.threshold = threshold
        self.current_defect: str | None = None
        self.streak: int = 0

    def process_event(self, event: InspectionEventIn) -> AlertPayload | None:
        if event.status == "PASSED" or not event.defects:
            self.current_defect = None
            self.streak = 0
            return None

        primary_defect = event.defects[0]

        if primary_defect == self.current_defect:
            self.streak += 1
        else:
            self.current_defect = primary_defect
            self.streak = 1

        if self.streak >= self.threshold:
            triggered_count = self.streak
            # إعادة الضبط بعد إطلاق التنبيه لتجنب إرسال تنبيه متكرر على كل زجاجة تالية
            self.current_defect = None
            self.streak = 0
            return AlertPayload(
                alert_type="CONSECUTIVE_DEFECT",
                severity="CRITICAL",
                defect_code=primary_defect,
                streak_count=triggered_count,
                line_id=event.line_id,
                batch_id=event.batch_id,
                message=(
                    f"Detected {primary_defect} in {triggered_count} consecutive bottles "
                    f"on {event.line_id} (batch {event.batch_id})."
                ),
            )

        return None