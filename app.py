from flask import Flask, jsonify, request
import sqlite3
from contextlib import closing


DATABASE = "app.db"

app = Flask(__name__)


def get_db_connection() -> sqlite3.Connection:
    """Create a SQLite connection with row access by column name."""
    conn = sqlite3.connect(DATABASE, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create schema and seed SDR data if table is empty."""
    with closing(get_db_connection()) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sdrs (
                    sdr_email TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    current_load INTEGER NOT NULL DEFAULT 0,
                    is_high_performer INTEGER NOT NULL DEFAULT 0 CHECK (is_high_performer IN (0, 1))
                )
                """
            )

            count = conn.execute("SELECT COUNT(*) AS count FROM sdrs").fetchone()["count"]

            if count == 0:
                seed_data = [
                    ("sdr1@cube.com", "SDR One", 3, 1),
                    ("sdr2@cube.com", "SDR Two", 5, 0),
                    ("sdr3@cube.com", "SDR Three", 2, 0),
                    ("sdr4@cube.com", "SDR Four", 4, 1),
                    ("sdr5@cube.com", "SDR Five", 1, 0),
                    ("sdr6@cube.com", "SDR Six", 6, 0),
                ]
                conn.executemany(
                    """
                    INSERT INTO sdrs (sdr_email, name, current_load, is_high_performer)
                    VALUES (?, ?, ?, ?)
                    """,
                    seed_data,
                )


def validate_payload(payload: dict) -> tuple[bool, str | None]:
    if not isinstance(payload, dict):
        return False, "Request body must be valid JSON."

    if "lead_email" not in payload or "score" not in payload:
        return False, "JSON body must include 'lead_email' and 'score'."

    if not isinstance(payload["lead_email"], str) or not payload["lead_email"].strip():
        return False, "'lead_email' must be a non-empty string."

    score = payload["score"]
    if not isinstance(score, int):
        return False, "'score' must be an integer from 0 to 100."

    if score < 0 or score > 100:
        return False, "'score' must be between 0 and 100."

    return True, None


def select_sdr_for_assignment(conn: sqlite3.Connection, score: int) -> sqlite3.Row | None:
    """
    Select one SDR according to rules:
      - score > 80: prioritize high performers
      - default: lowest current load
      - tie-breaker: alphabetical email
    """
    if score > 80:
        sdr = conn.execute(
            """
            SELECT sdr_email, current_load
            FROM sdrs
            WHERE is_high_performer = 1
            ORDER BY current_load ASC, sdr_email ASC
            LIMIT 1
            """
        ).fetchone()
        if sdr:
            return sdr

    return conn.execute(
        """
        SELECT sdr_email, current_load
        FROM sdrs
        ORDER BY current_load ASC, sdr_email ASC
        LIMIT 1
        """
    ).fetchone()


@app.route("/assign-lead", methods=["POST"])
def assign_lead():
    payload = request.get_json(silent=True)
    is_valid, error = validate_payload(payload)
    if not is_valid:
        return jsonify({"error": error}), 400

    score = payload["score"]

    try:
        with closing(get_db_connection()) as conn:
            # Begin an immediate transaction to reduce race conditions under concurrent writes.
            conn.execute("BEGIN IMMEDIATE")

            sdr = select_sdr_for_assignment(conn, score)
            if not sdr:
                conn.rollback()
                return jsonify({"error": "No SDRs available for assignment."}), 503

            new_load = sdr["current_load"] + 1
            conn.execute(
                "UPDATE sdrs SET current_load = ? WHERE sdr_email = ?",
                (new_load, sdr["sdr_email"]),
            )
            conn.commit()

            return jsonify(
                {
                    "assigned_sdr_email": sdr["sdr_email"],
                    "new_load": new_load,
                }
            ), 200
    except sqlite3.Error as exc:
        return jsonify({"error": f"Database error: {exc}"}), 500


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)