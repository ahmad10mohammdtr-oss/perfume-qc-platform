export interface Measurements {
  fill_level_pct: number;
  cap_angle_deg: number;
  label_angle_deg: number;
}

export interface InspectionEvent {
  line_id: string;
  batch_id: string;
  bottle_track_id: number;
  status: "PASSED" | "REJECTED";
  defects: string[];
  measurements: Measurements;
  snapshot_path: string | null;
  timestamp: string;
}

export interface AlertItem {
  alert_type: "CONSECUTIVE_DEFECT";
  severity: "CRITICAL";
  defect_code: string;
  streak_count: number;
  line_id: string;
  batch_id: string;
  message: string;
}