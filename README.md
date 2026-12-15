# Honey Pot Intelligence

A small, projector-friendly cyber-deception demo for a Python Community presentation. A Flask HR portal records requests and serves synthetic decoy content to make probing visible. This is a learning demo, not a production HR system or a substitute for a managed security product.

## Synthetic data notice

Every employee name, salary, email, phone number, identifier, and decoy credential in this project is fictional and intended only for testing. The employee dataset uses reserved `.example` email domains and clearly marked `TEST-NIDA` identifiers. Never replace it with real personnel data.

## Current project status

Phase 1 provides the portal, 25-row synthetic dataset, SQLite event logging, a deterministic fake export response, and the setup instructions below. The classifier, Gemini analysis/deception, dashboard, attack simulator, and expanded demo operations are planned follow-on phases.

## Requirements

- Windows VM with Python 3.11 or later and PowerShell
- Kali Linux VM on a VMware Host-only network for the contained demo
- Flask (installed from `requirements.txt`)

Keep the Windows VM firewall enabled. Bind the portal only to its Host-only adapter IP; do not expose it to a public or shared network. The optional NAT adapter is for the VM's internet access and should not be used to expose the portal.

## Setup (PowerShell)

```powershell
cd "D:\projects\HoneyPot Inteligence"
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `HOST_ONLY_IP` to the Windows VM's Host-only adapter IPv4 address. For a local-only preview, use `127.0.0.1`. The Phase 1 portal does not call Gemini; keep any future API key in `.env` and never commit that file.

## Run

```powershell
python portal.py
```

Open `http://<HOST_ONLY_IP>:8080/` in a browser. The database is created as `honeypot.db` the first time the app starts. Stop the server with Ctrl+C.

## Routes

| Route | Method | Purpose |
| --- | --- | --- |
| `/` | GET | Synthetic HR portal and helpdesk forms |
| `/lookup` | POST | Exact match by employee ID, full name, or test identifier |
| `/chat` | POST | Canned junior helpdesk reply |
| `/api/v1/staff-export` | GET | Decoy JSON export; listed as disallowed in `/robots.txt` |
| `/admin-login` | POST | Always-failing sign-in demo |
| `/robots.txt` | GET | Announces the decoy export route |

Each request is logged locally with its timestamp, source IP, user agent, endpoint, and submitted content. Request bodies are capped at 16 KB. Do not put real passwords or personal data into the demo.

## Safe demo boundary

Run attacks only from the Kali VM against the Windows VM's Host-only IP, with both VMs under your control. Do not scan other systems or networks. The export route returns a separate fake record, never employee rows. This initial phase is intentionally small; richer detection and dashboards are described in the project plan in `Honeypot.md`.

## Project files

```text
portal.py                       Flask routes and demo server
database.py                     SQLite schema and parameterized logging
data/synthetic_employees.csv    25 fictional lookup records
templates/index.html            Minimal portal page
.env.example                    Local configuration template
Honeypot.md                     Full phased project brief
```

## Troubleshooting

- **Address already in use:** choose another local port in `portal.py` or stop the process using port 8080.
- **Kali cannot connect:** confirm both VMs use the same Host-only network, the configured IP belongs to the Windows Host-only adapter, and the Windows firewall allows the demo port only from that subnet.
- **CSV or database error:** run commands from the project folder and confirm `data/synthetic_employees.csv` is present. The SQLite file is generated automatically.

## License and use

No license is specified yet. Use only for education and authorized, isolated demonstrations.
