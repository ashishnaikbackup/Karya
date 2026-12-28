"""Turn guide JSON into static HTML. All model text is escaped."""
import html
import json
import re

from .store import ROOT

e = html.escape


def slugify(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60] or "guide"


def validate(g):
    problems = []
    if not isinstance(g, dict):
        return ["not an object"]
    for key in ("title", "summary"):
        if not isinstance(g.get(key), str) or not g[key].strip():
            problems.append(f"missing {key}")
    sections = g.get("sections")
    if not isinstance(sections, list) or len(sections) < 3:
        return problems + ["needs at least 3 sections"]
    words = 0
    for s in sections:
        if not (isinstance(s, dict) and isinstance(s.get("heading"), str)
                and isinstance(s.get("paragraphs"), list)
                and all(isinstance(p, str) for p in s["paragraphs"])):
            return problems + ["bad section"]
        words += sum(len(p.split()) for p in s["paragraphs"])
    if words < 250:
        problems.append(f"too short ({words} words)")
    return problems


def page(title, desc, body, up=""):
    """up is the path from the page back to the site folder, so links work under any address."""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | Karya Study Tools</title>
<meta name="description" content="{e(desc)}">
<link rel="stylesheet" href="{up}style.css"></head>
<body><header><a href="{up}index.html">Karya Study Tools</a> <a href="{up}guides/index.html">Guides</a></header>
<main>{body}</main>
<footer><a href="{up}privacy.html">Privacy</a></footer></body></html>
"""


def build():
    out = ROOT / "site" / "guides"
    out.mkdir(parents=True, exist_ok=True)
    items = []
    for f in sorted((ROOT / "content" / "guides").glob("*.json")):
        g = json.loads(f.read_text(encoding="utf-8"))
        body = f"<h1>{e(g['title'])}</h1><p class='lead'>{e(g['summary'])}</p>"
        for s in g["sections"]:
            body += f"<h2>{e(s['heading'])}</h2>" + "".join(f"<p>{e(p)}</p>" for p in s["paragraphs"])
        (out / f"{f.stem}.html").write_text(page(g["title"], g["summary"], body, "../"), encoding="utf-8")
        items.append(f"<li><a href='{f.stem}.html'>{e(g['title'])}</a><br>{e(g['summary'])}</li>")
    (out / "index.html").write_text(
        page("Study guides", "Short, practical exam study guides.",
             f"<h1>Study guides</h1><ul class='list'>{''.join(items)}</ul>", "../"), encoding="utf-8")


if __name__ == "__main__":
    build()
