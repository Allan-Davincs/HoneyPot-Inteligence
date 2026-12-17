# Seven-minute presentation run sheet

## Before the audience arrives

1. Start the Windows VM on a VMware Host-only network; keep its firewall enabled.
2. Start the app and local dashboard using the README. Confirm the Host-only IP is correct.
3. In Kali, confirm `curl http://<WINDOWS_HOST_ONLY_IP>:8080/` reaches the portal.
4. Keep Gemini optional. The demo still works without a key or internet access.

## Talk track

| Time | Demonstration |
| --- | --- |
| 0:00–0:45 | Explain the isolated lab and that every person and credential is synthetic. |
| 0:45–1:30 | Show the HR page and perform one normal lookup. Contrast it with a suspicious request. |
| 1:30–2:30 | Run the included simulator or the Kali commands in the README. Describe rules as the fast reflex. |
| 2:30–3:30 | Open `/robots.txt`, then the decoy export. Explain why decoy data is separate from the lookup CSV. |
| 3:30–4:30 | Show the dashboard feed, attack and endpoint counts, and alert for the trap route. |
| 4:30–5:30 | Explain the ML model: character n-grams plus logistic regression, with held-out precision and recall. |
| 5:30–6:30 | Explain optional Gemini analysis and fake-record creation, timeout fallback, and why AI cannot block or run commands. |
| 6:30–7:00 | Close with limitations: synthetic lab data, a small teaching set, and human review of AI output. |

## If Kali is unavailable

Run `python simulate_attack.py` from Windows. It sends harmless requests to `127.0.0.1` only.
