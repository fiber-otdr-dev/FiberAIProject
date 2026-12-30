import sqlite3
from pathlib import Path
from datetime import datetime


DB_PATH = Path(__file__).resolve().parent / "otdr_diagnostics.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS traces (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                points_count INTEGER NOT NULL,
                metadata_count INTEGER NOT NULL,
                total_distance_km REAL NOT NULL,
                total_loss_db REAL NOT NULL,
                attenuation_db_per_km REAL NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trace_id INTEGER NOT NULL,
                distance_km REAL NOT NULL,
                delta_db REAL NOT NULL,
                event_type TEXT NOT NULL,
                FOREIGN KEY (trace_id) REFERENCES traces (id) ON DELETE CASCADE
            );
            """
        )


def save_analysis(result: dict) -> int:
    init_db()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO traces (
                filename, points_count, metadata_count,
                total_distance_km, total_loss_db, attenuation_db_per_km,
                status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                result["filename"],
                result["points_count"],
                result["metadata_count"],
                result["total_distance_km"],
                result["total_loss_db"],
                result["attenuation_db_per_km"],
                result["status"],
                created_at,
            ),
        )
        trace_id = cursor.lastrowid

        events = result.get("events", [])
        if events:
            conn.executemany(
                """
                INSERT INTO events (trace_id, distance_km, delta_db, event_type)
                VALUES (?, ?, ?, ?);
                """,
                [
                    (trace_id, ev["distance_km"], ev["delta_db"], ev["event_type"])
                    for ev in events
                ],
            )
        return trace_id


def list_traces() -> list[dict]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM traces ORDER BY id DESC;"
        ).fetchall()
        return [dict(r) for r in rows]


def get_trace_events(trace_id: int) -> list[dict]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM events WHERE trace_id = ? ORDER BY distance_km ASC;",
            (trace_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def save_ai_prediction(
    fault_type: str,
    fiber_length: float,
    fault_location: float | None,
    metrics: dict,
    points_count: int = 1000,
) -> int:
    loc_txt = f"@{fault_location}km" if fault_location is not None else ""
    result = {
        "filename": f"AI_{fault_type}{loc_txt}.sim",
        "points_count": points_count,
        "metadata_count": 0,
        "total_distance_km": round(float(fiber_length), 4),
        "total_loss_db": round(float(metrics.get("power_drop", 0.0)), 4),
        "attenuation_db_per_km": round(float(metrics.get("avg_attenuation", 0.0)), 4),
        "status": f"AI: {fault_type}",
        "events": [],
    }
    return save_analysis(result)


if __name__ == "__main__":
    from analyzer import analyze_otdr_file

    sample_file = "1x8splitter_0.2dBpKm_922pts_(1-2-3-4).tsv"
    analysis = analyze_otdr_file(sample_file)
    saved_id = save_analysis(analysis)
    print(f"Saved trace ID: {saved_id}")
    print("Traces count:", len(list_traces()))
    print("Events for trace:", get_trace_events(saved_id))