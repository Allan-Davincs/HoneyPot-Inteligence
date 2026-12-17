"""Optional Gemini 3.8 Interactions API client with a validated JSON response."""
import json
import logging
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

MODEL = "gemini-3.8-flash"
logger = logging.getLogger(__name__)

# All callers share a narrow envelope. Existing callers validate the fields they need.
JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string"},
        "attack_type": {"type": "string"},
        "severity": {"type": "string"},
        "intent": {"type": "string"},
        "explanation": {"type": "string"},
        "recommended_action": {"type": "string"},
        "summary": {"type": "string"},
        "next_steps": {"type": "array", "items": {"type": "string"}},
        "records": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "employee_id": {"type": "string"},
                    "full_name": {"type": "string"},
                    "email": {"type": "string"},
                    "department": {"type": "string"},
                    "temp_password": {"type": "string"},
                },
                "required": ["employee_id", "full_name", "email", "department", "temp_password"],
            },
        },
    },
}


def generate_json(prompt):
    """Return parsed JSON or None; never expose keys or raise into the request path."""
    key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        return None
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=5000))
        interaction = client.interactions.create(
            model=os.getenv("GEMINI_MODEL", MODEL),
            input=prompt,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": JSON_SCHEMA,
            },
            # The requests contain synthetic but attacker-controlled content.
            # Do not retain this one-shot analysis in server-side interaction history.
            store=False,
        )
        return json.loads(interaction.output_text or "")
    except Exception as exc:
        response = getattr(exc, "response", None)
        status = getattr(response, "status_code", None)
        # Report only status or exception class; never log request data or credentials.
        logger.warning("Gemini request failed (%s); using the local fallback.", status or type(exc).__name__)
        return None
