"""Small, thread-safe SQLite helpers for the demo portal."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "honeypot.db"


def connect():
    """Open a fresh connection per operation (safe across Flask threads)."""
    db = sqlite3.connect(DB_PATH, timeout=5)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS logs (
          id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, attacker_ip TEXT NOT NULL,
          user_agent TEXT NOT NULL, endpoint TEXT NOT NULL, payload TEXT NOT NULL,
          attack_type TEXT NOT NULL DEFAULT 'Normal Lookup', confidence REAL NOT NULL DEFAULT 0,
          ai_response TEXT NOT NULL DEFAULT '', is_honey_token INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS analysis (
          log_id INTEGER PRIMARY KEY, attack_type TEXT, severity TEXT, intent TEXT,
          explanation TEXT, recommended_action TEXT,
          FOREIGN KEY(log_id) REFERENCES logs(id)
        );
        CREATE TABLE IF NOT EXISTS honey_tokens (
          attacker_ip TEXT PRIMARY KEY, records TEXT NOT NULL, issued_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS alerts (
          id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, attacker_ip TEXT NOT NULL,
          severity TEXT NOT NULL, message TEXT NOT NULL
        );
        """)


def log_event(attacker_ip, user_agent, endpoint, payload, attack_type="Normal Lookup",
              confidence=0.0, ai_response="", is_honey_token=False):
    with connect() as db:
        cur = db.execute("""INSERT INTO logs
          (timestamp, attacker_ip, user_agent, endpoint, payload, attack_type, confidence, ai_response, is_honey_token)
          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
          (datetime.now(timezone.utc).isoformat(), attacker_ip, user_agent, endpoint,
           payload[:1000], attack_type, confidence, ai_response, int(is_honey_token)))
        return cur.lastrowid


def get_or_create_token(ip, records):
    with connect() as db:
        row = db.execute("SELECT records FROM honey_tokens WHERE attacker_ip=?", (ip,)).fetchone()
        if row:
            return json.loads(row["records"])
        db.execute("INSERT INTO honey_tokens VALUES (?, ?, ?)",
                   (ip, json.dumps(records), datetime.now(timezone.utc).isoformat()))
        return records
