"""Local backup demo; sends harmless probes only to the local portal."""
from http.client import HTTPConnection
from urllib.parse import urlencode

HOST, PORT = "127.0.0.1", 8080
PROBES = [
    ("normal lookup", "/lookup", {"query": "EMP-1001"}),
    ("SQL injection marker", "/lookup", {"query": "' OR 'x'='x' --"}),
    ("XSS marker", "/lookup", {"query": "<script>alert(1)</script>"}),
    ("path traversal marker", "/lookup", {"query": "../../etc/passwd"}),
    ("decoy export", "/api/v1/staff-export", None),
]

for title, path, form in PROBES:
    connection = HTTPConnection(HOST, PORT, timeout=3)
    try:
        body = urlencode(form) if form else None
        headers = {"Content-Type": "application/x-www-form-urlencoded"} if form else {}
        connection.request("POST" if form else "GET", path, body=body, headers=headers)
        response = connection.getresponse()
        response.read()
        print(f"{title}: HTTP {response.status}")
    except OSError as exc:
        print(f"Could not reach portal at http://{HOST}:{PORT}: {exc}")
        break
    finally:
        connection.close()
