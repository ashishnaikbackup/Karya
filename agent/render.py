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


NAV = (("index.html", "Home"), ("apps.html", "Apps"), ("guides/index.html", "Guides"),
       ("studio.html", "Studio"), ("agent.html", "Agent"), ("dashboard.html", "Dashboard"))


def page(title, desc, body, up=""):
    """up is the path from the page back to the site folder, so links work under any address."""
    nav = "".join(f'<a href="{up}{h}">{t}</a>' for h, t in NAV[1:])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | Karya</title>
<meta name="description" content="{e(desc)}">
<link rel="manifest" href="{up}manifest.json">
<link rel="icon" href="{up}icon.svg">
<link rel="stylesheet" href="{up}style.css"></head>
<body><header><nav class="bar"><a class="brand" href="{up}index.html">⚡ Karya</a>{nav}</nav></header>
<main>{body}</main>
<footer><a href="{up}privacy.html">Privacy</a> · <a href="mailto:ashishnaikbackup@gmail.com">Contact</a> · Some content is AI-written. Check important facts.</footer></body></html>
"""


def read_json(path, default):
    try:
        return json.loads((ROOT / path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def lines(name, k=12):
    p = ROOT / "memory" / name
    rows = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    return [r[2:] for r in rows if r.startswith("- ")][-k:][::-1]


def app_sources():
    return sorted((ROOT / "content" / "apps").glob("*.html"))


def app_title(source, fallback):
    m = re.search(r"<title>(.*?)</title>", source, re.I | re.S)
    return html.unescape(m.group(1).strip())[:60] if m else fallback


def build_apps():
    out = ROOT / "site" / "apps"
    out.mkdir(parents=True, exist_ok=True)
    for f in app_sources():
        source = f.read_text(encoding="utf-8")
        body = (f'<iframe sandbox="allow-scripts allow-forms" srcdoc="{e(source)}" title="app" '
                'style="width:100%;height:75vh;border:0;border-radius:16px;background:#fff"></iframe>')
        (out / f.name).write_text(page(app_title(source, f.stem), "An app built by Karya.", body, "../"), encoding="utf-8")


def build_data():
    """Snapshot of the agent and the app gallery for the static pages."""
    data = ROOT / "site" / "data"
    data.mkdir(exist_ok=True)
    apps = [{"file": f.name, "title": app_title(f.read_text(encoding="utf-8"), f.stem)} for f in app_sources()]
    model = ROOT / "memory" / "model.txt"
    support = str(read_json("memory/config.json", {}).get("support_url", ""))
    (data / "status.json").write_text(json.dumps({
        "apps": apps,
        "guides": len(list((ROOT / "content" / "guides").glob("*.json"))),
        "model": model.read_text().strip() if model.exists() else "default",
        "autopilot": bool(read_json("memory/config.json", {}).get("autopilot")),
        "support": support if support.startswith("https://") else "",
        "strategy": (ROOT / "memory" / "strategy.md").read_text(encoding="utf-8")[:1500]
        if (ROOT / "memory" / "strategy.md").exists() else "",
        "evolution": lines("evolution.md"), "journal": lines("journal.md"),
        "lessons": lines("lessons.md"),
    }), encoding="utf-8")


BASE = "https://ashishnaikbackup.github.io/Karya/"


def build_extras():
    """Sitemap for search engines and a friendly page for broken links."""
    site = ROOT / "site"
    urls = [p.relative_to(site).as_posix() for p in sorted(site.rglob("*.html")) if p.name != "404.html"]
    (site / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{BASE}{u}</loc></url>" for u in urls) + "</urlset>", encoding="utf-8")
    (site / "404.html").write_text(page(
        "Page not found", "This page does not exist.",
        f'<h1>Page not found</h1><p><a href="{BASE}">Go to the home page</a></p>', BASE), encoding="utf-8")


def build():
    build_data()
    build_apps()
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
    build_extras()


if __name__ == "__main__":
    build()
