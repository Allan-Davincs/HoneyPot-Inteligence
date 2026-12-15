"""Thread-safe SQLite access: each operation owns a short-lived connection."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(os.getenv("HONEYPOT_DB_PATH", Path(__file__).parent / "honeypot.db"))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect():
    """Yield a connection that always commits or rolls back, then closes."""
    db = sqlite3.connect(DB_PATH, timeout=8)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS logs (
          id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, attacker_ip TEXT NOT NULL,
          user_agent TEXT NOT NULL, endpoint TEXT NOT NULL, payload TEXT NOT NULL,
          attack_type TEXT NOT NULL DEFAULT 'Normal Lookup', confidence REAL NOT NULL DEFAULT 0,
          ai_response TEXT NOT NULL DEFAULT '', is_honey_token INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS analysis (
          log_id INTEGER PRIMARY KEY, attack_type TEXT, severity TEXT, intent TEXT,
          explanation TEXT, recommended_action TEXT);
        CREATE TABLE IF NOT EXISTS honey_tokens (
          attacker_ip TEXT PRIMARY KEY, records TEXT NOT NULL, issued_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS alerts (
          id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, attacker_ip TEXT NOT NULL,
          severity TEXT NOT NULL, message TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_logs_time ON logs(timestamp);
        CREATE INDEX IF NOT EXISTS idx_logs_ip ON logs(attacker_ip);
        """)


def log_event(ip, agent, endpoint, payload, label="Normal Lookup", confidence=0.0,
              response="", token=False):
    with connect() as db:
        cur = db.execute("INSERT INTO logs(timestamp,attacker_ip,user_agent,endpoint,payload,attack_type,confidence,ai_response,is_honey_token) VALUES(?,?,?,?,?,?,?,?,?)",
                         (now(), ip, agent[:250], endpoint, payload[:1000], label, confidence, response, int(token)))
        return cur.lastrowid


def get_or_create_token(ip, records):
    with connect() as db:
        row = db.execute("SELECT records FROM honey_tokens WHERE attacker_ip=?", (ip,)).fetchone()
        if row:
            return json.loads(row[0])
        db.execute("INSERT OR IGNORE INTO honey_tokens VALUES(?,?,?)", (ip, json.dumps(records), now()))
        row = db.execute("SELECT records FROM honey_tokens WHERE attacker_ip=?", (ip,)).fetchone()
        return json.loads(row[0])


def get_token(ip):
    with connect() as db:
        row = db.execute("SELECT records FROM honey_tokens WHERE attacker_ip=?", (ip,)).fetchone()
    return json.loads(row[0]) if row else None


def add_alert(ip, severity, message):
    with connect() as db:
        db.execute("INSERT INTO alerts(timestamp,attacker_ip,severity,message) VALUES(?,?,?,?)",
                   (now(), ip, severity, message[:500]))


def token_matches(ip, credential):
    with connect() as db:
        row = db.execute("SELECT records FROM honey_tokens WHERE attacker_ip=?", (ip,)).fetchone()
    if not row or not credential:
        return False
    return any(record.get("temp_password") == credential for record in json.loads(row[0]))


def save_analysis(log_id, result):
    with connect() as db:
        db.execute("INSERT OR REPLACE INTO analysis VALUES(?,?,?,?,?,?)",
                   (log_id, result.get("attack_type"), result.get("severity"), result.get("intent"),
                    result.get("explanation"), result.get("recommended_action")))
        db.execute("UPDATE logs SET attack_type=?, ai_response=? WHERE id=?",
                   (result.get("attack_type", ""), result.get("explanation", ""), log_id))
        if result.get("severity") in ("high", "critical"):
            row = db.execute("SELECT attacker_ip FROM logs WHERE id=?", (log_id,)).fetchone()
            db.execute("INSERT INTO alerts(timestamp,attacker_ip,severity,message) VALUES(?,?,?,?)",
                       (now(), row[0] if row else "unknown", result["severity"], result.get("recommended_action", "Review event")))


def recent_events(limit=100):
    with connect() as db:
        return [dict(r) for r in db.execute("""SELECT l.*, a.severity, a.explanation, a.intent, a.recommended_action
          FROM logs l LEFT JOIN analysis a ON a.log_id=l.id ORDER BY l.id DESC LIMIT ?""", (int(limit),))]


def clear_events():
    with connect() as db:
        db.execute("DELETE FROM analysis")
        db.execute("DELETE FROM alerts")
        db.execute("DELETE FROM logs")
        db.execute("DELETE FROM honey_tokens")
