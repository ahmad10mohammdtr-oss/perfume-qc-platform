from datetime import datetime, timezone
import requests


class InspectionAPIClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8000", timeout: float = 3.0) -> None:
        self.endpoint = f"{base_url.rstrip('/')}/api/v1/inspections"
        self.timeout = timeout

    def send_inspection(
        self,
        line_id: str,
        batch_id: str,
        bottle_track_id: int,
        status: str,
        defects: list[str],
        fill_level_pct: float,
        cap_angle_deg: float,
        label_angle_deg: float,
        snapshot_path: str | None = None,
    ) -> dict | None:
        payload = {
            "line_id": line_id,
            "batch_id": batch_id,
            "bottle_track_id": bottle_track_id,
            "status": status,
            "defects": defects,
            "measurements": {
                "fill_level_pct": fill_level_pct,
                "cap_angle_deg": cap_angle_deg,
                "label_angle_deg": label_angle_deg,
            },
            "snapshot_path": snapshot_path,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        try:
            response = requests.post(self.endpoint, json=payload, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            print(f"[API WARN] Failed to send inspection event: {exc}")
            return None