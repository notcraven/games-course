"""Build the site search index from the finished HTML in _site/.

Called at the end of build.py. Writes _site/assets/js/search-index.json: one entry per
lesson section (linked as lesson-K.html#sN, which opens that screen), per module overview,
practice, audit, and wrap-up page (knowledge checks are left out so search can't give away answers), per glossary term, and per h2 section of the other
reading pages. Standard library only, so it runs in the GitHub build.
"""
import html
import json
import re
from pathlib import Path

DROP = re.compile(r"<(script|style|svg|button|nav|template|select)\b.*?</\1>", re.S | re.I)
TAG = re.compile(r"<[^>]+>")
SPACE = re.compile(r"\s+")


def text(fragment):
    fragment = DROP.sub(" ", fragment)
    fragment = re.sub(r"<(input|textarea)\b[^>]*>", " ", fragment)
    fragment = re.sub(r"<span class=\"vh\">.*?</span>", " ", fragment)
    return SPACE.sub(" ", html.unescape(TAG.sub(" ", fragment))).strip()


def first(pattern, s, default=""):
    m = re.search(pattern, s, re.S)
    return text(m.group(1)) if m else default


def main_region(page):
    m = re.search(r'<main\b[^>]*>(.*)</main>', page, re.S)
    return m.group(1) if m else page


def split_by(region, opener):
    """Slices of region starting at each match of opener."""
    starts = [m.start() for m in re.finditer(opener, region)]
    return [region[a:b] for a, b in zip(starts, starts[1:] + [len(region)])]


def build(site: Path, titles: dict):
    entries = []

    def add(title, where, url, body):
        body = text(body) if "<" in body else body
        if body:
            entries.append({"t": title, "w": where, "u": url, "x": body})

    for page_path in sorted(site.glob("modules/*/*.html")):
        if page_path.stem == "check":
            continue  # knowledge-check pages would hand out the answers
        n = int(page_path.parent.name)
        rel = f"modules/{page_path.parent.name}/{page_path.name}"
        page = page_path.read_text(encoding="utf-8")
        region = main_region(page)
        h1 = first(r"<h1[^>]*>(.*?)</h1>", region)
        mod = f"Module {n}: {titles.get(n, '')}"
        if page_path.stem.startswith("lesson-"):
            kicker = first(r'<p class="kicker">(.*?)</p>', region).split(" · ")[0]
            art = region.split("</article>")[0]
            for sec in split_by(art, r'<section [^>]*class="screen"'):
                sn = re.search(r'data-screen="(\d+)"', sec).group(1)
                head = first(r"<h[23][^>]*>(.*?)</h[23]>", sec, h1)
                add(head, f"{mod} · {kicker}: {h1}", f"{rel}#s{sn}", sec)
        else:
            label = {"index": "Overview", "wrap-up": "Reflect and wrap up", "practice": "Practice",
                     "check": "Knowledge check", "audit": "Practice audit"}.get(page_path.stem, h1)
            body = region.split('<details class="refs">')[0]  # keep reference lists out of results
            add(h1 if page_path.stem == "index" else label, mod, rel, body)

    gl = (site / "glossary.html").read_text(encoding="utf-8")
    for m in re.finditer(r'<div class="gl-e" id="([^"]+)" data-gl>(.*?)(?=<div class="gl-e"|<h2|</main>)', gl, re.S):
        term = first(r"<(?:dt|h3|strong)[^>]*>(.*?)</(?:dt|h3|strong)>", m.group(2)) or m.group(1)
        add(term, "Glossary", f"glossary.html#{m.group(1)}", m.group(2))

    gp = site / "games.html"
    if gp.exists():
        for m in re.finditer(r'<li class="gm-card" id="([^"]+)"[^>]*>(.*?)</li>', gp.read_text(encoding="utf-8"), re.S):
            add(first(r"<h3>(.*?)</h3>", m.group(2)) or m.group(1), "Games Database", f"games.html#{m.group(1)}", m.group(2))

    pages = ["before-you-begin.html", "afterword.html", "accessibility.html", "appendix-b.html", "appendix-d.html",
             "practice-audit.html", "practice-audit-telehealth.html", "advocacy-assessment.html"] + \
            [f"parts/{p.name}" for p in sorted((site / "parts").glob("*.html"))]
    for rel in pages:
        p = site / rel
        if not p.exists():
            continue
        region = main_region(p.read_text(encoding="utf-8"))
        h1 = first(r"<h1[^>]*>(.*?)</h1>", region)
        kicker = first(r'<p class="kicker">(.*?)</p>', region)
        where = f"{kicker}: {h1}" if kicker else h1
        parts = re.split(r'(?=<h2 [^>]*id="[^"]+")', region)
        add(h1, where, rel, parts[0])
        for part in parts[1:]:
            hid = re.match(r'<h2 [^>]*id="([^"]+)"', part).group(1)
            add(first(r"<h2[^>]*>(.*?)</h2>", part), where, f"{rel}#{hid}", part)

    out = site / "assets/js/search-index.json"
    out.write_text(json.dumps(entries, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(entries), out.stat().st_size
