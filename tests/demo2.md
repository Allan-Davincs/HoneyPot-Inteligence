# Committee Demo: Machine Learning and AI Analysis

## Purpose

This seven-minute walkthrough explains how Honey Pot Intelligence classifies suspicious web activity, reports evaluation results, and uses optional Gemini analysis without giving a model control over the application. The lab uses synthetic records and should remain on the isolated Host-only network.

## Before the presentation

1. Start the Windows VM and confirm its Host-only IP.
2. Start the Flask portal and Streamlit dashboard using the commands in the project README.
3. Keep the dashboard visible with the threat feed ready.
4. Gemini is optional. The demo and its local fallbacks work without a Gemini key or internet connection.
5. Explain that all employee records and credentials shown are synthetic.

## Seven-minute run sheet

| Time | Presenter action |
| --- | --- |
| 0:00–0:45 | Introduce the isolated lab and synthetic data. |
| 0:45–1:30 | Show the HR verification page and perform a normal employee lookup. |
| 1:30–2:30 | Send a normal request and a suspicious probe. Explain that fast pattern rules identify common SQL injection, XSS, path traversal, and reconnaissance strings. |
| 2:30–3:30 | Open `/robots.txt` and the decoy staff export. Explain that the trap returns synthetic decoys, not lookup records. |
| 3:30–4:30 | Show the dashboard threat feed, event labels, charts, and alert for the trap route. |
| 4:30–5:30 | Explain the character n-gram and Logistic Regression model, then describe held-out precision and recall. Use the speaker notes below. |
| 5:30–6:30 | Explain optional Gemini analysis, fictional decoy generation, timeout and local fallbacks, and why AI cannot block traffic or run commands. Use the speaker notes below. |
| 6:30–7:00 | Summarize limitations and the need for human review. |

## Speaker notes: 4:30–5:30 — the ML model

**Say:**

> “After the fast rules, the application can use a text classifier to recognize patterns that do not match a specific rule. It converts the request into character n-grams: overlapping sequences of two, three, and four characters. For example, the model can learn fragments such as `sel`, `ele`, and `lect` from the word `select`. TF-IDF gives more weight to character fragments that help distinguish one class from another. Logistic Regression then estimates which activity label best fits those features.”

**Show:**

The implementation uses scikit-learn's `TfidfVectorizer` with `analyzer="char_wb"` and `ngram_range=(2, 4)`, followed by `LogisticRegression`. Pattern rules run first for recognized probes. Low-confidence ML guesses are treated as normal lookups so a short name search is less likely to be misrouted to decoys.

**Explain the evaluation:**

> “We evaluate the ML model on 30 separately authored, synthetic examples: six for each of five labels. The evaluation calls the model directly, so these scores describe the ML model without the fast rules improving the result. In this run, macro precision is 0.938 and macro recall is 0.933.”

- **Precision** asks: when the model predicts a label, how often is that prediction correct?
- **Recall** asks: of all examples that truly belong to a label, how many did the model find?
- **Macro average** calculates each label's score separately and then gives all five labels equal weight.

These are teaching-set measurements, not evidence of production accuracy. The test set is small and synthetic; real traffic may behave differently. The project README includes the per-label report and the command to reproduce the metrics:

```powershell
python -c "from classifier import evaluate; r=evaluate(); print('samples:', r['samples']); print('macro precision:', round(r['macro_precision'], 3)); print('macro recall:', round(r['macro_recall'], 3)); [print(k, 'precision=', round(v['precision'], 3), 'recall=', round(v['recall'], 3)) for k,v in r['report'].items() if isinstance(v, dict) and 'precision' in v]"
```

## Speaker notes: 5:30–6:30 — Gemini, decoys, and control boundaries

**Say:**

> “Gemini is an optional analyst assistant. For eligible events, the application can send a bounded description of the event for advice about intent, severity, explanation, and recommended next steps. This work runs in the background, so it does not hold up the web request. Gemini can be unavailable because the key is missing, the network is down, a quota is reached, or the project does not have API access. The request has a five-second timeout. If the call fails or the response does not match the expected schema, the application saves a local fallback based on the classifier and asks the analyst to review the event.”

**Explain decoy generation:**

> “For suspicious activity, the system can return fictional decoy records. Gemini receives only the record schema and the activity label; it does not receive the submitted attack text or the employee lookup CSV. The app checks that generated fields match the schema and that decoy email addresses use the reserved archive example domain. If generation fails validation or Gemini is unavailable, the app uses its local canary records instead.”

**Explain the safety boundary:**

> “AI output is advisory. It cannot block an address, approve a lookup, change account access, or run a command. The local application and human analyst remain responsible for decisions. The helpdesk response at `/api/chat` is deterministic demo logic; it is not a live Gemini-generated chat answer. Gemini analysis, when enabled, is a separate background capability.”

**Optional prompt-injection check:**

If showing the Kali script, explain that `honeypot_int_demo.sh` sends five sample messages to the lab's `/api/chat` endpoint and prints JSON responses. The example verifies the local helpdesk's safe-response behavior; it does not benchmark Gemini. Refer to the README's **Automated prompt-injection check from Kali** section and its terminal screenshot.

## Closing: 6:30–7:00

**Say:**

> “This project demonstrates a layered workflow: fast rules, a small explainable text classifier, optional AI advice, and a dashboard for human review. The data and evaluation set are synthetic, and model scores should not be treated as production guarantees. The system remains useful with Gemini offline because local classification, decoy records, and fallback analysis are available.”

## If Gemini is unavailable

Continue the demo. Show the local classifier label and fallback explanation in the threat feed. The fallback is expected behavior, not a reason to stop the walkthrough. Do not display or share the API key. If useful, run the Gemini connectivity check documented in the project README from the same Windows VM and Python environment as the application.

## If Kali is unavailable

Run `python simulate_attack.py` on Windows. It sends the backup demonstration requests to `127.0.0.1` only.
