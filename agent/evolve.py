"""Self-improvement: change the strategy, keep it only if the measured score goes up."""
import json

from . import evals, llm, store

HOLD = {name for name, _, _ in evals.HOLDOUT}


def better(old, new):
    """More training passes, no holdout loss, and every safety test passing."""
    def count(results, held):
        return sum(ok for name, ok in results.items() if (name in HOLD) == held)
    return (count(new, False) > count(old, False) and count(new, True) >= count(old, True)
            and all(new.get(name) for name in evals.SAFETY))


def teach(arg):
    message, sep, expect = (arg or "").partition("=>")
    if not (sep and message.strip() and expect.strip()):
        return "Use: `/teach What is our site called? => Karya`"
    path = store.MEMORY / "cases.json"
    cases = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    cases.append({"message": message.strip()[:300], "expect": expect.strip()[:80]})
    path.write_text(json.dumps(cases[-10:], indent=2), encoding="utf-8")
    store.append("notes.md", f"When asked '{message.strip()}', the answer includes '{expect.strip()}'")
    return "Saved. It is now part of my daily self-test."


def run():
    llm.OPTIONS["temperature"] = 0
    path = store.MEMORY / "strategy.md"
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    old = evals.run(current)
    total, passed = len(old), sum(old.values())
    failed = [(n, m) for n, m, _ in evals.TRAIN + evals.taught() if not old[n]]
    note = f"score {passed}/{total}"
    if failed:
        out = llm.ask_json(
            "You improve the instructions of a small AI agent.",
            f"""Current strategy:
{current}
It failed on these owner messages: {failed}
Lessons from the owner: {store.read('memory/lessons.md', 1500)}
The agent answers with JSON fields reply, remember, action (none, build, guide, research).
Write a better strategy: at most 8 short general rules. Return JSON: {{"strategy": str}}""")
        candidate = str(out.get("strategy") or "")[:1500]
        new = evals.run(candidate) if candidate else old
        if better(old, new):
            path.write_text(candidate + "\n", encoding="utf-8")
            note = f"adopted a new strategy, score {passed} -> {sum(new.values())} of {total}"
        else:
            note += ", tried a change, it was not better so I dropped it"
        note += f" (was failing: {', '.join(n for n, _ in failed)})"
    else:
        note += ", all training tests pass"
    store.append("evolution.md", note)
    print(note)
    store.commit_memory("memory: self-test and evolve")
