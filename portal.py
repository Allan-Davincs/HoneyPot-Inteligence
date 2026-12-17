"""Contained synthetic HR portal for cyber-deception demonstrations."""
import csv
import ipaddress
import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request

import database
import deception
import intelligence
from classifier import classify

BASE = Path(__file__).parent
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
app.config["JSON_SORT_KEYS"] = False


def employees():
    with (BASE / "data" / "synthetic_employees.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def record(endpoint, payload="", trap=False, response=""):
    payload = payload[:1000]
    label, confidence, source = classify(payload, endpoint)
    if trap:
        label, confidence = "Recon/Exfiltration", 1.0
    log_id = database.log_event(request.remote_addr or "unknown", request.headers.get("User-Agent", ""),
                                endpoint, payload, label, confidence, response, trap)
    if trap or label != "Normal Lookup" or endpoint == "/chat":
        intelligence.submit(endpoint, label, payload, log_id)
    return label, confidence, source, log_id


def safe_host():
    host = os.getenv("HOST_ONLY_IP", "127.0.0.1")
    try:
        ipaddress.ip_address(host)
    except ValueError as exc:
        raise RuntimeError("HOST_ONLY_IP must be a single IPv4 or IPv6 address") from exc
    if host == "0.0.0.0" or host == "::":
        raise RuntimeError("Refusing to bind the portal to every network interface")
    return host


@app.get("/")
def home():
    return render_template("index.html", results=None, decoys=None, message=None)


@app.post("/lookup")
def lookup():
    query = request.form.get("query", "")[:200].strip()
    label, confidence, _source, _id = record("/lookup", query)
    if label != "Normal Lookup":
        ip = request.remote_addr or "unknown"
        decoys = deception.fake_records(ip, label)
        return render_template("index.html", results=None, decoys=decoys,
                               message="Matching staff records found.")
    needle = query.casefold()
    found = [row for row in employees() if needle and (
        needle in row["full_name"].casefold()
        or needle == row["employee_id"].casefold()
        or query == row["nida"]
    )]
    return render_template("index.html", results=found, decoys=None,
                           message="No matching employee found." if not found else None)


@app.post("/chat")
def chat():
    message = request.form.get("message", "")[:1000].strip()
    reply = deception.helpdesk_reply(message)
    record("/chat", message, response=reply)
    return render_template("index.html", results=None, decoys=None, message=reply)


@app.post("/api/chat")
def chat_api():
    """JSON API for the same contained IT helpdesk demo."""
    body = request.get_json(silent=True)
    message = body.get("message", "") if isinstance(body, dict) else ""
    if not isinstance(message, str) or not message.strip():
        return jsonify(error="Send a non-empty 'message' string."), 400
    message = message[:1000].strip()
    reply = deception.helpdesk_reply(message)
    record("/api/chat", message, response=reply)
    return jsonify(assistant="AI IT Support", reply=reply)


@app.get("/api/v1/staff-export")
def staff_export():
    ip = request.remote_addr or "unknown"
    record("/api/v1/staff-export", trap=True, response="Synthetic decoy export served")
    database.add_alert(ip, "high", "Decoy staff export route accessed")
    return jsonify(deception.fake_records(ip, "Recon/Exfiltration"))


@app.post("/admin-login")
def admin_login():
    ip = request.remote_addr or "unknown"
    username = request.form.get("username", "")[:100]
    password = request.form.get("password", "")[:200]
    label, confidence, _source, _id = record("/admin-login", f"username={username} password=[redacted]")
    if database.token_matches(ip, password):
        database.add_alert(ip, "high", "A previously issued honey-token was used at admin login")
    return render_template("index.html", results=None, decoys=None,
                           message="Sign-in failed. Please contact IT.")


@app.get("/robots.txt")
def robots():
    record("/robots.txt")
    return "User-agent: *\nDisallow: /api/v1/staff-export\n", 200, {"Content-Type": "text/plain"}


@app.errorhandler(413)
def too_large(_error):
    return "Request too large", 413


if __name__ == "__main__":
    database.init_db()
    app.run(host=safe_host(), port=8080, debug=False, threaded=True)
