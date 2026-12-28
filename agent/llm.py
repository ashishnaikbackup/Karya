"""Open-weight model served by Ollama on the Actions runner. No API key, no account."""
import json
import os
import pathlib
import urllib.error
import urllib.request

_CHOSEN = pathlib.Path(__file__).resolve().parent.parent / "memory" / "model.txt"
MODEL = os.environ.get("KARYA_MODEL") or (_CHOSEN.read_text().strip() if _CHOSEN.exists() else "qwen3.5:4b")
URL = "http://127.0.0.1:11434/api/chat"
OPTIONS = {}  # the self-test sets temperature 0 so scores are comparable


class LLMError(Exception):
    pass


def _ask(system, prompt, **extra):
    body = json.dumps({
        "model": MODEL, "stream": False, "think": False,
        "options": {"num_ctx": 16384, "num_predict": 6000, "temperature": 0.4, "seed": 7, **OPTIONS},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        **extra,
    }).encode()
    try:
        req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=1500) as res:
            return json.load(res)["message"]["content"]
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as e:
        raise LLMError(f"Local model failed: {type(e).__name__} {getattr(e, 'code', '')}") from e


def ask_text(system, prompt):
    return _ask(system, prompt)


def ask_json(system, prompt):
    try:
        out = json.loads(_ask(system, prompt, format="json"))
    except ValueError as e:
        raise LLMError("The model returned broken JSON.") from e
    if not isinstance(out, dict):
        raise LLMError("The model returned the wrong shape.")
    return out
