from dataclasses import dataclass, field


@dataclass
class InspectionROI:
    # حدود منطقة الفحص داخل الإطار بالبكسل
    x_min: int
    y_min: int
    x_max: int
    y_max: int
    # إحداثي خط التحفيز العمودي الذي يحدد لحظة الفحص
    trigger_x: int
    # مجموعة المعرفات التي تم فحصها لمنع تكرار الفحص لنفس الزجاجة
    inspected_ids: set[int] = field(default_factory=set)
    # تخزين آخر إحداثي X لكل track_id لرصد اتجاه العبور بدقة
    last_x_by_track: dict[int, float] = field(default_factory=dict)

    def contains_center(self, cx: float, cy: float) -> bool:
        return self.x_min <= cx <= self.x_max and self.y_min <= cy <= self.y_max

    def should_inspect(self, track_id: int, cx: float, cy: float) -> bool:
        # الحصول على الموقع السابق للزجاجة إن وجد، ثم تحديثه بالموقع الحالي
        prev_cx = self.last_x_by_track.get(track_id)
        self.last_x_by_track[track_id] = cx

        # تجاهل الزجاجة إذا تم فحصها سابقاً أو خرجت عن منطقة الفحص
        if track_id in self.inspected_ids:
            return False
        if not self.contains_center(cx, cy):
            return False

        # إذا لم يكن هناك موقع سابق، نتحقق من تجاوز الخط مباشرة؛ وإلا نتحقق من العبور من اليسار إلى اليمين
        crossed_line = (
            cx >= self.trigger_x
            if prev_cx is None
            else (prev_cx < self.trigger_x <= cx)
        )

        if crossed_line:
            self.inspected_ids.add(track_id)
            return True

        return False