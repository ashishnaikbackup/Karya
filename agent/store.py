"""Memory files, git and GitHub helpers."""
import datetime
import json
import os
import pathlib
import re
import subprocess
import urllib.request

from .safety import scrub

ROOT = pathlib.Path(__file__).resolve().parent.parent
MEMORY = ROOT / "memory"


def today():
    return datetime.date.today().isoformat()


def read(path, limit=6000):
    p = ROOT / path
    return p.read_text(encoding="utf-8")[-limit:] if p.exists() else ""


def append(name, line):
    MEMORY.mkdir(exist_ok=True)
    line = " ".join(scrub(str(line)).split())[:400]
    with open(MEMORY / name, "a", encoding="utf-8") as f:
        f.write(f"- {today()}: {line}\n")


def recall(query, k=8):
    """Long-term memory: the past lines that share the most words with the query."""
    words = {w for w in re.findall(r"[a-z0-9]{3,}", query.lower())}
    scored = []
    for name in ("notes.md", "lessons.md", "journal.md", "backlog.md"):
        p = MEMORY / name
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines() if p.exists() else []):
            hit = len(words & set(re.findall(r"[a-z0-9]{3,}", line.lower())))
            if line.startswith("- ") and hit:
                scored.append((hit, i, line))
    return "\n".join(line for _, _, line in sorted(scored, reverse=True)[:k])


def context():
    return "\n\n".join(f"## {n}\n{read('memory/' + n, 1500)}"
                       for n in ("playbook.md", "notes.md", "lessons.md", "backlog.md", "journal.md"))


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def commit_memory(message):
    """Commit memory/ to the default branch, retrying if another run pushed first."""
    git("add", "memory")
    if not git("status", "--porcelain", "memory").strip():
        return
    git("commit", "-m", message)
    for attempt in range(4):
        try:
            git("pull", "--rebase", "--autostash")
            git("push")
            return
        except subprocess.CalledProcessError:
            if attempt == 3:
                raise


def api(method, path, payload=None):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}{path}",
        json.dumps(payload).encode() if payload is not None else None,
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
         "Accept": "application/vnd.github+json"}, method=method)
    with urllib.request.urlopen(req, timeout=60) as res:
        return json.load(res)


def config():
    path = MEMORY / "config.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def set_config(**changes):
    MEMORY.mkdir(exist_ok=True)
    (MEMORY / "config.json").write_text(json.dumps({**config(), **changes}), encoding="utf-8")


def publish(branch, title, body):
    """Content goes live directly on autopilot, otherwise as a pull request. Code never uses this."""
    if not config().get("autopilot"):
        return "Ready for your review: " + open_pull_request(branch, title, body)
    git("add", "content", "site")
    git("commit", "-m", title)
    for attempt in range(4):
        try:
            git("pull", "--rebase", "--autostash")
            git("push")
            break
        except subprocess.CalledProcessError:
            if attempt == 3:
                raise
    return "Published on autopilot. It appears on your site in a few minutes."


def open_pull_request(branch, title, body):
    """Commit the working tree changes on a new branch and open a PR. Returns a link."""
    base = git("rev-parse", "--abbrev-ref", "HEAD").strip()
    git("checkout", "-b", branch)
    try:
        git("add", "agent", "content", "site", "memory/playbook.md")
        git("commit", "-m", title)
        git("push", "-u", "origin", branch)
    finally:
        git("checkout", base)
    try:
        return api("POST", "/pulls", {"title": title, "head": branch, "base": base,
                                      "body": scrub(body)})["html_url"]
    except Exception:  # PR creation is blocked until the repo setting is switched on
        repo = os.environ["GITHUB_REPOSITORY"]
        return f"https://github.com/{repo}/compare/{base}...{branch}?expand=1"
