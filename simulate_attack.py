"""Local backup demo; sends harmless probes only to the local portal."""
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8080"
PROBES = [
    ("normal lookup", "/lookup", {"query": "EMP-1001"}),
    ("SQL injection marker", "/lookup", {"query": "' OR 'x'='x' --"}),
    ("XSS marker", "/lookup", {"query": "<script>alert(1)</script>"}),
    ("path traversal marker", "/lookup", {"query": "../../etc/passwd"}),
    ("decoy export", "/api/v1/staff-export", None),
]

for title, path, form in PROBES:
    req = Request(BASE + path, data=urlencode(form).encode() if form else None,
                  headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urlopen(req, timeout=3) as response:
            print(f"{title}: HTTP {response.status}")
    except URLError as exc:
        print(f"Could not reach portal at {BASE}: {exc}")
        break
