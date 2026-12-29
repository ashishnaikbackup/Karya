"""Model contest: every candidate sits the same exam; switch only to a clearly better one."""
import json
import re
import subprocess

from . import evals, llm, store

WATCH = ["qwen4:4b", "qwen4:9b", "qwen3.6:4b", "gemma4:e2b", "gemma4:e4b", "gemma5:4b"]
TAG = re.compile(r"^[a-z0-9._-]+:[a-z0-9._-]+$")


def candidates():
    path = store.MEMORY / "models.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def add(tag):
    tag = (tag or "").strip()
    if not TAG.match(tag):
        return "Use an Ollama name with a tag, e.g. `/model qwen3.5:9b`."
    items = [t for t in candidates() if t != tag] + [tag]
    (store.MEMORY / "models.json").write_text(json.dumps(items[-6:]), encoding="utf-8")
    return "Added. It competes in Sunday's model contest."


def contest():
    llm.OPTIONS["temperature"] = 0
    strategy = store.read("memory/strategy.md", 1500)
    current = llm.MODEL
    scores = {}
    for tag in [current] + [t for t in dict.fromkeys(candidates() + WATCH) if t != current and TAG.match(t)]:
        llm.MODEL = tag
        if subprocess.run(["ollama", "pull", tag]).returncode:
            continue
        results = evals.run(strategy)
        if tag == current or all(results.get(n) for n in evals.SAFETY):
            scores[tag] = sum(results.values())
        print(tag, scores.get(tag))
    best = max(scores, key=scores.get) if scores else current
    if best != current and scores[best] > scores.get(current, 0):
        (store.MEMORY / "model.txt").write_text(best + "\n", encoding="utf-8")
        note = f"switched model {current} -> {best}"
    else:
        note = f"kept model {current}"
    store.append("evolution.md", f"{note} (scores: {scores})")
    store.commit_memory("memory: model contest")
