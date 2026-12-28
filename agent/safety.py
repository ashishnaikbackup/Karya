"""Guard rails. The agent is NOT allowed to edit this file."""
import re

# Files /upgrade may rewrite (through a pull request only).
UPGRADABLE = re.compile(r"^(agent/(?!safety\.py$)[a-z_]+\.py|memory/playbook\.md)$")
SECRET = re.compile(r"(AIza[0-9A-Za-z_\-]{20,}|gh[pousr]_[0-9A-Za-z]{20,}|github_pat_\w{20,})")


def scrub(text):
    """Never write a key into the repo or a comment."""
    return SECRET.sub("[removed-secret]", text or "")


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
