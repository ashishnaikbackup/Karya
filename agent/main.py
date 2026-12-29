"""Entry point: python -m agent.main chat|daily|learn"""
import datetime
import json
import os
import re
import sys

from . import evolve, llm, models, skills, store
from .safety import check_app, scrub

HELP = """**Commands**
- `/build <app>` make a small web app and open a pull request
- `/research <question>` look it up on Wikipedia
- `/teach <message> => <word>` add a test I must learn to pass
- `/autopilot on|off` publish apps and guides without asking
- `/support <https link>` show a support button on the site
- `/model <name:tag>` try another open model in the weekly contest
- `/guide <topic>` write a guide and open a pull request
- `/upgrade <what>` change my own code, as a pull request
- `/status` what I have been doing
- anything else: just talk to me"""


def event():
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        return json.load(f)


def handle(message, history=""):
    cmd, _, arg = message.strip().partition(" ")
    cmd = cmd.lower()
    if cmd == "/help":
        return HELP
    if cmd == "/status":
        return "**Recent work**\n" + (store.read("memory/journal.md", 2000) or "Nothing yet.") + \
            "\n\n**Self-improvement log**\n" + (store.read("memory/evolution.md", 1500) or "Not run yet.")
    if cmd == "/build":
        return skills.build_app(arg) if arg else "Tell me what to build, e.g. `/build a pomodoro timer`."
    if cmd == "/research":
        return skills.research(arg) if arg else "Ask me something to look up."
    if cmd == "/teach":
        return evolve.teach(arg)
    if cmd == "/autopilot" and arg in ("on", "off"):
        store.set_config(autopilot=arg == "on")
        return f"Autopilot {arg}."
    if cmd == "/support":
        if arg and not re.fullmatch(r"https://[^\s\"'<>]{4,200}", arg):
            return "Send `/support https://your-page` or `/support` on its own to remove it."
        store.set_config(support_url=arg)
        return "Support button " + ("set. It shows on the home page after the next deploy." if arg else "removed.")
    if cmd == "/model":
        return models.add(arg)
    if cmd == "/guide":
        return skills.write_guide(arg)
    if cmd == "/upgrade":
        return skills.upgrade(arg or "Fix the most important weakness you can see.")
    return skills.chat(message, history)


def chat():
    ev = event()
    owner = ev["repository"]["owner"]["login"]
    if ev["sender"]["login"] != owner:  # second lock; the workflow checks this too
        return
    issue = ev["issue"]
    history = ""
    if "comment" in ev:
        message = ev["comment"]["body"]
        comments = store.api("GET", f"/issues/{issue['number']}/comments?per_page=100")
        history = f"{issue['title']}\n{issue.get('body') or ''}\n" + "\n".join(
            f"{c['user']['login']}: {c['body']}" for c in comments[:-1]
            if c["user"]["login"] in (owner, "github-actions[bot]"))
    else:
        message = issue.get("body") or issue["title"]
    try:
        reply = handle(message or "", history)
    except llm.LLMError as err:
        reply = f"I couldn't reach my model. {err}"
    except Exception as err:  # tell the owner instead of failing silently
        store.append("lessons.md", f"Crash: {type(err).__name__}: {err}")
        reply = f"Something broke ({type(err).__name__}). I noted it; try `/upgrade fix the last crash`."
    store.api("POST", f"/issues/{issue['number']}/comments", {"body": scrub(reply)})
    store.commit_memory("memory: chat")


def daily():
    monday = datetime.date.today().weekday() == 0
    try:
        day = datetime.date.today().weekday()
        result = skills.write_guide() if day in (0, 3) else None
        if day == 5:  # Saturday: build something useful unprompted
            idea = llm.ask_json(skills.SYSTEM, store.context() + "\n\nName one small, new, useful tool for "
                                'engineering students. Return JSON {"request": str}').get("request")
            result = skills.build_app(str(idea)) if idea else None
        if result is None:
            out = llm.ask_json(skills.SYSTEM, store.context() +
                               '\n\nDaily reflection. Return JSON {"lesson": str, "idea": str}: one thing '
                               'to do better and one new, specific website task. Empty strings if none.')
            if out.get("lesson"):
                store.append("lessons.md", out["lesson"])
            if out.get("idea"):
                store.append("backlog.md", out["idea"])
            result = "Reflected on recent work."
    except llm.LLMError as err:
        result = f"Daily run skipped: {err}"
    store.append("journal.md", result)
    store.commit_memory("memory: daily run")
    if monday:
        store.api("POST", "/issues", {
            "title": f"Weekly report {store.today()}",
            "body": scrub(store.read("memory/journal.md", 3000) + "\n\nReply here to steer next week.")})
    print(result)


def smoke():
    """Prove the real model can talk and build. Fails the run if it cannot."""
    out = llm.ask_json(skills.SYSTEM, 'Say hello. Return JSON: {"reply": str}')
    print("reply:", out.get("reply"))
    assert out.get("reply"), "empty reply"
    page, problem = check_app(llm.ask_text(skills.SYSTEM,
        "Output only one complete HTML file starting <!doctype html>, with <head> and <title>: "
        "a button that counts taps. Inline script only."))
    print("app:", problem or f"ok, {len(page)} bytes")
    assert not problem, problem


def learn():
    """Remember whether the owner merged or rejected a proposal."""
    pr = event()["pull_request"]
    if not pr["head"]["ref"].startswith("karya/"):
        return
    verdict = "merged" if pr.get("merged") else "REJECTED, avoid work like this"
    store.append("lessons.md", f"Owner {verdict}: {pr['title']}")
    store.commit_memory("memory: learn from review")


if __name__ == "__main__":
    {"chat": chat, "daily": daily, "learn": learn, "smoke": smoke, "evolve": evolve.run, "models": models.contest}[sys.argv[1]]()
