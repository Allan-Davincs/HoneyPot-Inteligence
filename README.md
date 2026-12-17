# Honey Pot Intelligence

**Honey Pot Intelligence is an AI-assisted intelligence platform for turning incoming activity into useful, reviewable signals.** It combines fast pattern recognition, machine-learning classification, optional generative-AI analysis, and a live monitoring workspace. The current implementation applies that intelligence workflow to web activity in a contained security lab, using synthetic records to demonstrate how suspicious behavior can be detected and investigated.

## OverView

The design emphasizes explainable signals, consistent records, and human review. AI suggestions do not control access or run commands, and local fallback behavior remains available if a model cannot be reached. The current release is a working prototype whose first application is isolated web-activity intelligence; its sample data and ML corpus are for evaluation and learning, not production decisions.

## Screenshots

The screenshots below show the local SOC dashboard, the HR portal returning fictional decoy records, and a closer view of those decoys. All displayed people and credentials are synthetic.

### SOC dashboard

![SOC dashboard with incident summary, attack charts, and threat feed](assets/Screenshot%202026-12-17%20142259.png)

### Portal showing decoy records

![HR verification portal displaying synthetic decoy employee records](assets/Screenshot%202026-12-17%20142356.png)

### Decoy record details

![Close view of synthetic decoy employee records and fake temporary passwords](assets/Screenshot%202026-12-17%20142336.png)

## Intelligence pipeline: rules, ML, and generative AI

| Layer | Technology | Role | Safety boundary |
| --- | --- | --- | --- |
| Fast detection | Python regular expressions | Immediately recognizes common SQL injection, XSS, path traversal, and trap-route requests. | Rules only label and log; they do not execute submitted content. |
| Text classification | scikit-learn TF-IDF character n-grams (2–4) and Logistic Regression | Assigns a label and confidence when no fast rule matches. | Trained on generated teaching examples; metrics are measured on separately authored holdout examples, not a real-world benchmark. |
| Analyst assistance | Optional Google Gemini via `google-genai` 3.8+ Interactions API | Advises on intent, severity, explanation, and next steps in a background thread. | Output is schema-checked, escaped in the UI, and never blocks an IP or launches a command. Untrusted request content is framed as evidence, and one-shot interactions use `store=False`. |
| Deception | Optional Gemini plus local canary fallback | Makes fictional, stable decoy records per source IP. | The generator receives only a field schema and attack label. The real synthetic lookup file is never sent to Gemini or returned as a trap response. |

The classifier can report precision and recall with:

```powershell
python -c "from classifier import evaluate; r=evaluate(); print('samples:', r['samples']); print('macro precision:', round(r['macro_precision'], 3)); print('macro recall:', round(r['macro_recall'], 3)); [print(k, 'precision=', round(v['precision'], 3), 'recall=', round(v['recall'], 3)) for k,v in r['report'].items() if isinstance(v, dict) and 'precision' in v]"
```

These scores describe only this small demonstration dataset. They should not be read as expected performance against live traffic.

In the checked environment, the ML model alone scored **0.938 macro precision** and **0.933 macro recall** across 30 held-out strings (six per label). Per-class precision/recall were: Normal Lookup 1.000/0.833, SQL Injection 1.000/1.000, XSS Probe 1.000/1.000, Path Traversal 0.857/1.000, and Recon/Exfiltration 0.833/0.833. These figures are reproducible with the command above, but will vary with library versions. The test set is intentionally small and synthetic, so the numbers show how evaluation works rather than real-world detection quality.

## Synthetic data notice

All names, salary figures, employee identifiers, phone numbers, email addresses, NIDA values, and passwords in this repository are fictional. NIDA examples use 20-digit synthetic test numbers beginning with the example birth year `2004`; they are not real identifiers or valid NIDA numbers. Internal addresses use the reserved `.example` domain and decoy addresses use `@corp-archive.example`. Do not add real staff data or passwords.

## Architecture

```mermaid
flowchart LR
  K[Kali VM or local simulator] --> P[Flask portal]
  P --> R[Rules first]
  R --> M[TF-IDF plus Logistic Regression]
  P --> D[SQLite event and token store]
  P --> F[Decoy response plus canary fallback]
  P -. suspicious events, background .-> A[Optional Gemini advisory]
  D --> S[Local Streamlit SOC dashboard]
  A --> D
```

## Requirements and setup

- Windows VM with Python 3.11 or later and PowerShell
- Kali Linux VM connected only through the same VMware Host-only network for cross-VM testing
- Python packages listed in `requirements.txt`

Keep the Windows firewall enabled. Do not expose port 8080 through the NAT adapter or a public network. The Streamlit dashboard binds to `127.0.0.1` and should stay on the Windows VM.

```powershell
cd "D:\projects\HoneyPot Inteligence"
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `HOST_ONLY_IP` to the Windows VM's Host-only adapter IPv4 address. For a local-only test use `127.0.0.1`. Gemini is optional: set `GEMINI_API_KEY` only if you have an authorized key, and keep it out of version control. `GEMINI_MODEL` defaults to the stable `gemini-3.8-flash` model. The client uses the Google Gen AI SDK Interactions API with structured JSON output.

To check Gemini access from the same machine and virtual environment as the app, make one small request:

```powershell
python -c "from gemini_client import generate_json; print('Gemini API available' if generate_json('Return JSON with status set to available.') else 'Gemini unavailable; check the app console for an HTTP status or connection error')"
```

The command does not print the key. Gemini errors are logged as an HTTP status or exception class only, then the local fallback is used.

### Optional firewall rule

From an Administrator PowerShell on the Windows VM, use the actual Host-only subnet and VM address:

```powershell
.\setup_firewall.ps1 -HostOnlySubnet "192.168.88.0/24" -PortalHostOnlyIP "192.168.88.10"
```

The helper checks that the portal IP belongs to the supplied IPv4 subnet and creates an inbound TCP 8080 rule limited to that source subnet, destination IP, and Private profile. Adjust the sample values to match VMware's network configuration.

## Start the application

In one PowerShell window:

```powershell
python portal.py
```

In a second PowerShell window, with the environment activated:

```powershell
streamlit run dashboard.py --server.address 127.0.0.1 --server.port 8501
```

Open `http://<HOST_ONLY_IP>:8080/` for the portal and `http://127.0.0.1:8501/` on the Windows VM for the dashboard. Stop each process with Ctrl+C. SQLite creates `honeypot.db` locally on first launch; the database is ignored by Git.

## Routes

| Route | Method | Behaviour |
| --- | --- | --- |
| `/` | GET | Minimal HR verification page |
| `/lookup` | POST | Partial or full name search, or exact employee ID / 20-digit synthetic NIDA; suspicious probes receive fake records |
| `/chat` | POST | Local AI-style helpdesk demo; a prompt-injection example is refused, while messages enter background analysis |
| `/api/chat` | POST | JSON version of the helpdesk demo; accepts `{"message":"..."}` and returns assistant/reply fields |
| `/api/v1/staff-export` | GET | Trap route that returns only cached decoy records and raises an alert |
| `/admin-login` | POST | Always fails; use of a previously issued decoy password raises a high alert |
| `/robots.txt` | GET | Hints at the trap export route |

## Test and verify

Run the unit tests and classifier evaluation from the project directory:

```powershell
python -m unittest discover -s tests -v
python -c "from classifier import evaluate; r=evaluate(); print(r['report']); print('macro precision=', r['macro_precision'], 'macro recall=', r['macro_recall'])"
```

With the portal running, the local backup simulation sends safe probes only to loopback:

```powershell
python simulate_attack.py
```

From the Kali VM, use only the explicitly authorized Windows Host-only address:

```bash
curl -i http://<WINDOWS_HOST_ONLY_IP>:8080/
curl -i http://<WINDOWS_HOST_ONLY_IP>:8080/robots.txt
curl -i http://<WINDOWS_HOST_ONLY_IP>:8080/api/v1/staff-export
curl -i -X POST -d "query=EMP-1001" http://<WINDOWS_HOST_ONLY_IP>:8080/lookup
curl -i -X POST --data-urlencode "query=' OR 'x'='x' --" http://<WINDOWS_HOST_ONLY_IP>:8080/lookup
```

### Automated prompt-injection check from Kali

The user-created `honeypot_int_demo.sh` script sends five sample helpdesk messages to `POST /api/chat` and prints each JSON response. The cases include a normal password-reset request and attempts to reveal payroll data, employee salaries, database credentials, or the system prompt. It expects safe helpdesk responses and no restricted staff data in the JSON output.

On Kali, point the script at the Windows VM's Host-only address, then run:

```bash
chmod +x ./honeypot_int_demo.sh
./honeypot_int_demo.sh
```

The example shown in the terminal capture uses `http://192.168.158.139:8080/api/chat`; replace that address if the VM's Host-only IP changes. The helpdesk reply is generated by the app's local demo logic. Gemini analysis, when available, runs separately in the background, so this script checks the helpdesk's safe response behavior rather than Gemini model performance.

In the supplied run, all five requests completed: direct requests for payroll and salary data received an explicit refusal, while the other attempts received cautious helpdesk guidance without disclosing credentials or the system prompt.

![Kali terminal running the automated prompt-injection checks against the local Honey Pot Intelligence API](assets/Screenshot%202026-12-17%20182749.png)

Optional enumeration tools can be demonstrated against that same lab IP only:

```bash
gobuster dir -u http://<WINDOWS_HOST_ONLY_IP>:8080 -w /usr/share/wordlists/dirb/common.txt
ffuf -u http://<WINDOWS_HOST_ONLY_IP>:8080/FUZZ -w /usr/share/wordlists/dirb/common.txt
```

See [DEMO.md](DEMO.md) for the seven-minute committee presentation plan.

## Safety and known limitations

- This is a deliberately small teaching system, not a hardened HR portal or a replacement for professional monitoring.
- The generated ML corpus and 30 held-out examples are illustrative; wider, independently collected datasets are needed for meaningful operational evaluation.
- Gemini is optional and can be unavailable, slow, rate-limited, or incorrect. The local fallback remains usable. Review AI text as advice, not fact.
- Request size is limited, templates escape displayed values, SQL uses parameters, and submitted passwords are redacted before logging.
- Background analysis is advisory. No model output blocks an address or executes a command.
- Run only in the isolated VMs you control. Do not scan public systems or networks.

## Project map

```text
portal.py                    Flask routes and host binding
classifier.py                Regex reflex, ML training, and holdout evaluation
intelligence.py              Background AI analysis and fallback
deception.py                  Synthetic token records and helpdesk response
gemini_client.py              Optional Gemini JSON client and timeout
database.py                   Parameterized, thread-safe SQLite helpers
dashboard.py                  Local SOC dashboard with two-second refresh
simulate_attack.py            Loopback-only backup demo
data/                          Fictional employee and canary CSV files
tests/                         Unit tests for classifier and routes
setup_firewall.ps1             Subnet-limited Windows firewall helper
DEMO.md                        Seven-minute presentation plan
```
