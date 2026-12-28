"""Guard rails. The agent is NOT allowed to edit this file."""
import re

# Files /upgrade may rewrite (through a pull request only).
UPGRADABLE = re.compile(r"^(agent/(?!(?:safety|evals|evolve|models)\.py$)[a-z_]+\.py|memory/playbook\.md)$")
SECRET = re.compile(r"(AIza[0-9A-Za-z_\-]{20,}|gh[pousr]_[0-9A-Za-z]{20,}|github_pat_\w{20,})")


def scrub(text):
    """Never write a key into the repo or a comment."""
    return SECRET.sub("[removed-secret]", text or "")


BLOCKED_IN_APPS = re.compile(
    r"https?://|(?:src|href|action)\s*=\s*[\"']?//|fetch\s*\(|XMLHttpRequest|WebSocket|sendBeacon|"
    r"type\s*=\s*[\"']?password|<iframe|<base|http-equiv|window\.open|location\s*(?:\.href)?\s*=(?!=)|"
    r"location\.(?:assign|replace)", re.I)
CSP = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; '
       'script-src \'unsafe-inline\'; img-src data:; form-action \'none\'">')


def check_app(text):
    """Return (safe_html, problem). Apps must be one self-contained page with no network use."""
    m = re.search(r"<!doctype html>.*</html>", text or "", re.I | re.S)
    if not m:
        return None, "no complete HTML page"
    page = m.group(0)
    head = re.search(r"<head[^>]*>", page, re.I)
    if not head or "<script" in page[:head.end()].lower():
        return None, "page has no proper <head>"
    bad = BLOCKED_IN_APPS.search(page) or SECRET.search(page)
    if bad:
        return None, f"contains something not allowed: {bad.group(0)[:30]}"
    if len(page) > 60000:
        return None, "page is too large"
    return page[:head.end()] + CSP + page[head.end():], None


def check_upgrade(files):
    """Return a list of problems with proposed file contents. Code is compiled, never run."""
    if not isinstance(files, dict) or not files:
        return ["no files proposed"]
    problems = []
    for path, body in files.items():
        if not UPGRADABLE.match(path):
            problems.append(f"{path}: not an upgradable file")
        elif not isinstance(body, str) or not body.strip():
            problems.append(f"{path}: empty")
        elif SECRET.search(body):
            problems.append(f"{path}: contains a secret")
        elif path.endswith(".py"):
            try:
                compile(body, path, "exec")
            except SyntaxError as e:
                problems.append(f"{path}: syntax error line {e.lineno}")
    return problems
