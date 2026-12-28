"""Gemini REST client with model fallback. Standard library only."""
import json
import os
import time
import urllib.error
import urllib.request

MODELS = os.environ.get("KARYA_MODELS") or "gemini-3.8-flash,gemini-3.5-flash-lite"
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"


class LLMError(Exception):
    pass


def ask_json(system, prompt):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise LLMError("GEMINI_API_KEY secret is missing (Settings > Secrets and variables > Actions).")
    body = json.dumps({
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }).encode()
    errors = []
    for model in [m.strip() for m in MODELS.split(",") if m.strip()]:
        for attempt in range(3):
            req = urllib.request.Request(URL.format(model), body, {
                "Content-Type": "application/json", "x-goog-api-key": key})
            try:
                with urllib.request.urlopen(req, timeout=180) as res:
                    data = json.load(res)
                text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]
                               if not p.get("thought"))
                out = json.loads(text)
                if not isinstance(out, dict):
                    raise ValueError("not a JSON object")
                return out
            except urllib.error.HTTPError as e:
                errors.append(f"{model}: HTTP {e.code}")
                if e.code not in (429, 500, 503):
                    break
            except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as e:
                errors.append(f"{model}: {type(e).__name__}")
            time.sleep(20 * (attempt + 1))
    raise LLMError("All models failed: " + "; ".join(errors[-4:]))
