from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any

BASE_DIR = Path(__file__).resolve()
PROJECT_ROOT = BASE_DIR.parents[2] if BASE_DIR.parent.name == "app" else BASE_DIR.parents[1]
DB_PATH = PROJECT_ROOT / "storage" / "qc_platform.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS inspections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                line_id TEXT NOT NULL,
                batch_id TEXT NOT NULL,
                bottle_track_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                defects_json TEXT NOT NULL,
                fill_level_pct REAL NOT NULL,
                cap_angle_deg REAL NOT NULL,
                label_angle_deg REAL NOT NULL,
                snapshot_path TEXT,
                timestamp TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                line_id TEXT NOT NULL,
                batch_id TEXT NOT NULL,
                defect_code TEXT NOT NULL,
                severity TEXT NOT NULL,
                streak_count INTEGER NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def insert_inspection(event: dict[str, Any]) -> None:
    measurements = event.get("measurements", {})
    ts = event.get("timestamp") or datetime.now(timezone.utc).isoformat()
    defects = event.get("defects", [])

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO inspections (
                line_id, batch_id, bottle_track_id, status, defects_json,
                fill_level_pct, cap_angle_deg, label_angle_deg, snapshot_path, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event.get("line_id", "LINE-01"),
                event.get("batch_id", "BATCH-001"),
                int(event.get("bottle_track_id", 0)),
                event.get("status", "PASSED"),
                json.dumps(defects, ensure_ascii=False),
                float(measurements.get("fill_level_pct", 0.0)),
                float(measurements.get("cap_angle_deg", 0.0)),
                float(measurements.get("label_angle_deg", 0.0)),
                event.get("snapshot_path"),
                ts,
            ),
        )
        conn.commit()
        
def insert_alert(alert: dict[str, Any]) -> None:
    created_at = alert.get("created_at") or datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO alerts (
                line_id, batch_id, defect_code, severity, streak_count, message, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                alert.get("line_id", "LINE-01"),
                alert.get("batch_id", "BATCH-001"),
                alert.get("defect_code", "UNKNOWN"),
                alert.get("severity", "CRITICAL"),
                int(alert.get("streak_count", 3)),
                alert.get("message", "تنبيه عطل متكرر"),
                created_at,
            ),
        )
        conn.commit()


def get_alerts(limit: int = 20) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT line_id, batch_id, defect_code, severity, streak_count, message, created_at
            FROM alerts
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [
        {
            "line_id": row["line_id"],
            "batch_id": row["batch_id"],
            "defect_code": row["defect_code"],
            "severity": row["severity"],
            "streak_count": row["streak_count"],
            "message": row["message"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]

def get_inspections(limit: int = 50) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT line_id, batch_id, bottle_track_id, status, defects_json,
                   fill_level_pct, cap_angle_deg, label_angle_deg, snapshot_path, timestamp
            FROM inspections
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    results: list[dict[str, Any]] = []
    for row in rows:
        results.append(
            {
                "line_id": row["line_id"],
                "batch_id": row["batch_id"],
                "bottle_track_id": row["bottle_track_id"],
                "status": row["status"],
                "defects": json.loads(row["defects_json"] or "[]"),
                "measurements": {
                    "fill_level_pct": row["fill_level_pct"],
                    "cap_angle_deg": row["cap_angle_deg"],
                    "label_angle_deg": row["label_angle_deg"],
                },
                "snapshot_path": row["snapshot_path"],
                "timestamp": row["timestamp"],
            }
        )
    return results