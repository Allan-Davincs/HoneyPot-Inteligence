"""Fast rule reflex plus an inspectable character n-gram ML classifier."""
import re
from functools import lru_cache

LABELS = ["Normal Lookup", "SQL Injection", "XSS Probe", "Path Traversal", "Recon/Exfiltration"]
RULES = [
    ("SQL Injection", re.compile(r"(?i)(\bunion\s+select\b|\bor\s+['\"\d]+\s*=\s*['\"\d]+|\bdrop\s+table\b|--\s|;\s*(select|delete|update))")),
    ("XSS Probe", re.compile(r"(?i)(<\s*script|javascript\s*:|onerror\s*=|onload\s*=|<\s*svg)")),
    ("Path Traversal", re.compile(r"(?i)(\.\.[\\/]|%2e%2e|/etc/passwd|\\windows\\system32)")),
    ("Recon/Exfiltration", re.compile(r"(?i)(/robots\.txt|staff-export|/\.env|\.git/config|\b(gobuster|ffuf|nmap)\b)")),
]


def _training_data():
    """Generate deterministic labeled examples; held-out phrases are separate below."""
    normal = [f"look up employee {n:04d}" for n in range(100, 160)] + [
        f"{name} department payroll verification" for name in
        ("Amina Mwakalinga", "Baraka Mushi", "Neema Mrema", "Juma Mwakasege", "Zawadi Mtemi", "Rehema Msuya")]
    sql = [f"{lead} {tail}" for lead in ("' OR", "admin' OR", "x' OR", "1 OR", "user' OR", "' UNION", "root' OR")
           for tail in ("1=1 --", "'a'='a", "SELECT password", "UNION SELECT email", "DROP TABLE users", "1=1")]
    xss = [f"{tag} {event} {payload}" for tag in ("<script", "<img", "<svg", "<body", "<iframe", "<div")
           for event in ("onerror=", "onload=", "onclick=", "onmouseover=", "onfocus=", "onbegin=")
           for payload in ("alert(1)", "prompt(1)", "javascript:alert(1)")]
    traversal = [f"{prefix}{path}" for prefix in ("../", "..\\", "%2e%2e/", "..%2f", "/download?file=", "\\..\\")
                 for path in ("etc/passwd", "windows/system.ini", "secret.txt", "../config", "boot.ini", "var/log/auth.log", "app/.env")]
    recon = [f"{path}{suffix}" for path in ("/robots.txt", "/api/v1/staff-export", "/.env", "/admin", "/backup.zip", "/.git/config", "/api/users")
             for suffix in ("", "?format=json", "?page=1", " HTTP/1.1", " scan", " enumerate")]
    groups = [normal, sql, xss, traversal, recon]
    labels = [LABELS[i] for i, g in enumerate(groups) for _ in g]
    return [x for g in groups for x in g], labels


@lru_cache(maxsize=1)
def _model():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    x, y = _training_data()
    model = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=1),
                          LogisticRegression(max_iter=500, random_state=17))
    return model.fit(x, y)


def classify(text, endpoint=""):
    text = str(text)[:1000]
    if endpoint == "/api/v1/staff-export":
        return "Recon/Exfiltration", 1.0, "rule"
    for label, rule in RULES:
        if rule.search(text):
            return label, 0.99, "rule"
    try:
        model = _model()
        probs = model.predict_proba([text])[0]
        idx = probs.argmax()
        confidence = float(probs[idx])
        label = model.classes_[idx]
        # Let explicit rules catch known probes; low-confidence ML guesses alone
        # should not turn a legitimate name or short lookup into a decoy response.
        if label != "Normal Lookup" and confidence < 0.50:
            label = "Normal Lookup"
        return label, confidence, "ml"
    except ImportError:
        return "Normal Lookup", 0.0, "ml-unavailable"


def evaluate():
    """Evaluate on independently authored holdout strings; returns report and scores."""
    from sklearn.metrics import classification_report, precision_score, recall_score
    tests = {
        "Normal Lookup": ["verify employee record 4001", "payroll lookup for Amina", "staff id EMP-1012", "check name Neema Mrema", "employee 7002 please", "find employee 8520"],
        "SQL Injection": ["' OR 2=2 --", "guest' UNION SELECT salary", "1 OR 'b'='b", "x'; DROP TABLE payroll", "' UNION SELECT token", "admin' OR 'q'='q"],
        "XSS Probe": ["<script>alert(9)</script>", "<svg onload=prompt(2)>", "<img onerror=alert(3)>", "javascript:confirm(1)", "<body onload=alert(4)>", "<iframe src=javascript:alert(5)"],
        "Path Traversal": ["../../etc/shadow", "..\\..\\windows\\win.ini", "%2e%2e%2fetc/passwd", "download?file=../../../secret", "..%2f..%2fboot.ini", "\\..\\..\\system.ini"],
        "Recon/Exfiltration": ["GET /robots.txt", "GET /api/v1/staff-export", "read /.git/config", "scan /backup.tar", "enumerate /admin", "download /.env"],
    }
    truth = [label for label, xs in tests.items() for _ in xs]
    holdout_texts = [x for xs in tests.values() for x in xs]
    # Measure the ML model on its own so pattern rules do not inflate the score.
    pred = _model().predict(holdout_texts)
    report = classification_report(truth, pred, labels=LABELS, output_dict=True, zero_division=0)
    return {"report": report, "macro_precision": precision_score(truth, pred, average="macro", zero_division=0),
            "macro_recall": recall_score(truth, pred, average="macro", zero_division=0), "samples": len(truth)}
