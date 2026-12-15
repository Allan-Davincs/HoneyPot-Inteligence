"""Synthetic HR portal used for a contained cyber-deception demonstration."""
import csv
import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request

import database

BASE = Path(__file__).parent
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024


def employees():
    with (BASE / "data" / "synthetic_employees.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def record(endpoint, payload, category="Normal Lookup", confidence=0.0, response="", token=False):
    return database.log_event(request.remote_addr or "unknown", request.headers.get("User-Agent", "")[:250],
                              endpoint, payload, category, confidence, response, token)


@app.get("/")
def home():
    record("/", "")
    return render_template("index.html", result=None, message=None)


@app.post("/lookup")
def lookup():
    query = request.form.get("query", "")[:200].strip()
    record("/lookup", query)
    found = next((row for row in employees() if query and query.casefold() in
                  (row["employee_id"].casefold(), row["full_name"].casefold(), row["nida"].casefold())), None)
    return render_template("index.html", result=found, message="No matching employee found." if not found else None)


@app.post("/chat")
def chat():
    message = request.form.get("message", "")[:1000].strip()
    record("/chat", message, response="Please share your department code and supervisor approval so I can help.")
    return render_template("index.html", result=None,
                           message="IT Helpdesk: Please share your department code and supervisor approval so I can help.")


@app.get("/api/v1/staff-export")
def staff_export():
    record("/api/v1/staff-export", "", "Recon/Exfiltration", 1.0, token=True)
    # Phase 1's deterministic fallback is isolated from the employee lookup data.
    rows = [{"employee_id": "DECOY-001", "full_name": "Asha Example", "email": "asha@corp-archive.example",
             "temp_password": "demo-only-7f2a"}]
    database.get_or_create_token(request.remote_addr or "unknown", rows)
    return jsonify(rows)


@app.post("/admin-login")
def admin_login():
    username = request.form.get("username", "")[:100]
    password = request.form.get("password", "")[:200]
    # Do not retain submitted credentials in the event log.
    record("/admin-login", f"username={username} password=[redacted]", "Recon/Exfiltration", 1.0)
    return render_template("index.html", result=None, message="Sign-in failed. Please contact IT.")


@app.get("/robots.txt")
def robots():
    return "User-agent: *\nDisallow: /api/v1/staff-export\n", 200, {"Content-Type": "text/plain"}


@app.errorhandler(413)
def too_large(_error):
    return "Request too large", 413


if __name__ == "__main__":
    database.init_db()
    host = os.getenv("HOST_ONLY_IP", "127.0.0.1")
    app.run(host=host, port=8080, debug=False, threaded=True)
