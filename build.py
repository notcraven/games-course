"""Build the Co-op Mode course site into _site/.

    python build.py            # build
    python build.py --serve    # build, then serve at http://localhost:8000

Content lives in content/. Every link in the output is relative, so the site works
on GitHub Pages under any repository name and when opened from a folder.
"""
import datetime
import json
import math
import random
import re
import shutil
import sys
from pathlib import Path

import markdown
import yaml
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import narration  # noqa: E402
from jinja2 import Environment, FileSystemLoader, select_autoescape

sys.path.insert(0, str(Path(__file__).parent / "tools"))
from screens import split_screens  # noqa: E402

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
OUT = ROOT / "_site"

env = Environment(loader=FileSystemLoader(ROOT / "templates"),
                  autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)

MD_EXT = ["tables", "admonition", "attr_list", "md_in_html", "sane_lists",
          "toc", "smarty"]
# smarty curls any straight quotes typed in the editor; dashes and ellipses are left as written
MD_CFG = {"toc": {"permalink": False, "toc_depth": "2-3"},
          "smarty": {"smart_dashes": False, "smart_ellipses": False, "smart_angled_quotes": False}}


def label_cells(html):
    """In tables with three or more columns, give each cell after the first a data-label
    from its column header, so phones (where the header row is hidden) still say which
    column a value belongs to."""
    def one(m):
        t = m.group(0)
        heads = [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"<th[^>]*>(.*?)</th>", t, re.S)]
        if len(heads) < 3:
            return t

        def row(r):
            i = iter(range(len(heads)))
            def cell(c):
                k = next(i, None)
                if not k:
                    return c.group(0)
                return c.group(0).replace("<td", f'<td data-label="{heads[k]}"', 1)
            return re.sub(r"<td[^>]*>", cell, r.group(0))
        return re.sub(r"<tr>.*?</tr>", row, t, flags=re.S)
    return re.sub(r"<table>.*?</table>", one, html, flags=re.S)


def md(text, chapter=None, root=""):
    html = markdown.markdown(text, extensions=MD_EXT, extension_configs=MD_CFG)
    return link_chapters(label_cells(html), chapter, root)


def md_inline(text):
    html = markdown.markdown(text)
    return re.sub(r"^<p>(.*)</p>$", r"\1", html.strip(), flags=re.S)


env.filters["md"] = lambda t: markdown.markdown(t or "")
env.filters["mdi"] = md_inline

LIVE = set()


def link_chapters(html, current=None, root=""):
    """Link 'Module 4' and 'Modules 4 and 5' to their module pages."""
    parts = re.split(r"(<[^>]+>)", html)
    depth_a = 0
    pat = re.compile(r"\b(Modules?)\s+(\d+(?:\s*(?:,|and|–|-)\s*\d+)*)")

    def num_link(n):
        n = int(n)
        if n == current or not 1 <= n <= 24:
            return str(n)
        return f'<a class="xref" href="{root}modules/{n:02d}/index.html">{n}</a>'

    def repl(m):
        nums = re.sub(r"\d+", lambda d: num_link(d.group()), m.group(2))
        return f"{m.group(1)} {nums}"

    for i, p in enumerate(parts):
        if p.startswith("<a ") or p == "<a>":
            depth_a += 1
        elif p == "</a>":
            depth_a -= 1
        elif not p.startswith("<") and depth_a == 0:
            parts[i] = pat.sub(repl, p)
    return "".join(parts)


def hero_svg():
    """Hero picture: four comic panels of game objects (a controller, pixel hearts over a health bar,
    a save icon, a level-up starburst). Pop art style to match creativemodecounseling.com."""
    heart = [".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."]
    def pix(x0, y0, u, fill, cols=None):
        out = []
        for r, row in enumerate(heart):
            for c, ch in enumerate(row):
                if ch == "X" and (cols is None or c in cols):
                    out.append(f'<rect x="{x0 + c * u}" y="{y0 + r * u}" width="{u}" height="{u}"/>')
        return f'<g fill="{fill}" shape-rendering="crispEdges">' + "".join(out) + "</g>"
    u, hy = 9, 58
    hearts = ""
    for i, hx in enumerate((337, 414, 491)):
        hearts += pix(hx + 5, hy + 5, u, "#141414")                       # hard shadow
        if i < 2:
            hearts += pix(hx, hy, u, "#FFF8E7")
        else:                                                              # the last heart is half full
            hearts += pix(hx, hy, u, "#A8185F")
            hearts += pix(hx, hy, u, "#FFF8E7", cols={0, 1, 2})
    panel = lambda x, y, rot, cx, cy, color: (
        f'<g transform="rotate({rot} {cx} {cy})"><rect x="{x + 8}" y="{y + 8}" width="270" height="210" fill="#141414"/>'
        f'<rect x="{x}" y="{y}" width="270" height="210" fill="{color}" stroke="#141414" stroke-width="5"/>'
        f'<rect x="{x}" y="{y}" width="270" height="210" fill="url(#hero-dots)"/>')
    pad = "M85,82 H225 Q255,82 263,118 L273,163 Q279,192 255,194 Q237,195 224,173 L211,153 H99 L86,173 Q73,195 55,194 Q31,192 37,163 L47,118 Q55,82 85,82 Z"
    floppy = "M95,282 H193 L215,304 V420 H95 Z"
    burst = "529.0,367.7 485.2,375.1 505.5,414.7 465.7,394.9 458.9,438.9 438.3,399.5 406.9,431.0 413.4,387.0 369.5,394.1 400.6,362.4 361.0,342.3 404.8,334.9 384.5,295.3 424.3,315.1 431.1,271.1 451.7,310.5 483.1,279.0 476.6,323.0 520.5,315.9 489.4,347.6"
    return ('<svg viewBox="0 0 600 480" role="img" aria-labelledby="hero-svg-t" preserveAspectRatio="xMidYMid meet">'
        '<title id="hero-svg-t">Four comic panels: a game controller, pixel hearts over a health bar, a save icon, and a level-up starburst</title>'
        '<defs><pattern id="hero-dots" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="6.0" cy="6.0" r="2.4" fill="#141414" opacity="0.22"/></pattern></defs>'
        # 1. controller
        + panel(20, 20, -2, 155, 125, "#19B8C9")
        + f'<path d="{pad}" transform="translate(6 6)" fill="#141414"/>'
        f'<path d="{pad}" fill="#FFF8E7" stroke="#141414" stroke-width="5" stroke-linejoin="round"/>'
        '<g fill="#141414"><rect x="91" y="98" width="18" height="48" rx="2"/><rect x="76" y="113" width="48" height="18" rx="2"/>'
        '<rect x="137" y="122" width="14" height="7" rx="3.5"/><rect x="159" y="122" width="14" height="7" rx="3.5"/></g>'
        '<g stroke="#141414" stroke-width="3"><circle cx="210" cy="103" r="10" fill="#FFD83B"/><circle cx="229" cy="122" r="10" fill="#FF4FA3"/>'
        '<circle cx="210" cy="141" r="10" fill="#19B8C9"/><circle cx="191" cy="122" r="10" fill="#7B4AE2"/></g></g>'
        # 2. hearts and health bar
        + panel(310, 20, 1.5, 445, 125, "#FF4FA3") + hearts
        + '<rect x="345" y="146" width="200" height="40" fill="#141414" transform="translate(5 5)"/>'
        '<rect x="345" y="146" width="200" height="40" fill="#FFF8E7" stroke="#141414" stroke-width="5"/>'
        '<rect x="352" y="153" width="130" height="26" fill="#FFD83B"/>'
        '<path d="M352,153 h130 v8 h-130z" fill="#fff" opacity=".55"/>'
        '<text x="360" y="174" font-family="Bangers, Impact, sans-serif" font-size="22" fill="#141414" letter-spacing="1">HP</text></g>'
        # 3. save icon
        + panel(20, 250, 1, 155, 355, "#FFD83B")
        + f'<path d="{floppy}" transform="translate(7 7)" fill="#141414"/>'
        f'<path d="{floppy}" fill="#7B4AE2" stroke="#141414" stroke-width="5" stroke-linejoin="round"/>'
        '<rect x="122" y="282" width="62" height="40" fill="#FFF8E7" stroke="#141414" stroke-width="5"/>'
        '<rect x="161" y="290" width="13" height="24" fill="#141414"/>'
        '<rect x="113" y="345" width="84" height="60" fill="#FFF8E7" stroke="#141414" stroke-width="5"/>'
        '<text x="155" y="386" text-anchor="middle" font-family="Bangers, Impact, sans-serif" font-size="30" fill="#141414" letter-spacing="1.5">SAVE</text></g>'
        # 4. level up
        + panel(310, 250, -1.5, 445, 355, "#7B4AE2")
        + f'<polygon points="{burst}" transform="translate(6 6)" fill="#141414"/>'
        f'<polygon points="{burst}" fill="#FFD83B" stroke="#141414" stroke-width="6" stroke-linejoin="round"/>'
        '<g transform="rotate(-8 445 355)" font-family="Bangers, Impact, sans-serif" text-anchor="middle" fill="#141414" letter-spacing="1.5">'
        '<text x="445" y="350" font-size="38">LEVEL</text><text x="445" y="388" font-size="42">UP!</text></g></g>'
        '</svg>')


def smart(s):
    """Curly quotes for hand-written YAML text."""
    s = re.sub(r'(^|[\s(\[—])"', "\\1\u201c", s)
    s = s.replace('"', "\u201d")
    s = re.sub(r"(^|[\s(\[—“])'", "\\1\u2018", s)
    return s.replace("'", "\u2019")


def smarten(obj):
    if isinstance(obj, str):
        return smart(obj)
    if isinstance(obj, list):
        return [smarten(x) for x in obj]
    if isinstance(obj, dict):
        return {k: (v if k == "slug" else smarten(v)) for k, v in obj.items()}
    return obj


def write(rel, html):
    dest = OUT / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")


NARRATION = {}                     # audio id -> text to speak (see tools/narration.py)
LISTEN_REGIONS = {"lesson.html": "[data-screen]", "module_index.html": "[data-listen-read]", "page.html": "[data-listen-read]",
                  "practice.html": "[data-listen-read]", "check.html": "[data-listen-read]", "wrapup.html": "[data-listen-read]"}


SITE_URL = "https://games.creativemodecounseling.com/"
SITEMAP = []   # pages search engines should index, collected as they render
# While True, every page gets noindex and the sitemap is empty, so search engines drop the course.
# Crawling stays allowed: search engines have to read a page to see its noindex tag.
# Set to False when Cort's LLPC is issued and the course is ready to be found.
HIDE_FROM_SEARCH = True
# The footer's About the author link goes to Cort's practice site. Keep False until the LLPC is issued:
# that page describes him as an LLPC.
SHOW_AUTHOR_LINK = False
AUTHOR_URL = "https://creativemodecounseling.com/about.html"
CAPSTONE_MINUTES = (45, 60)  # keep in step with the time line in content/pages/capstone.md

PAGE_DESCRIPTIONS = {
    "start-here.html": "What Co-op Mode covers, who it's for, how it handles evidence, and how to use the modules, reading settings, and saved progress.",
    "index.html": "A self-paced course for therapists on delivering evidence-based skills through the video games clients already play.",
    "accessibility.html": "How Co-op Mode is built and tested for accessibility, its known limitations, and how to report a barrier.",
    "gaming-history-interview.html": "A printable gaming history interview guide for therapists: intake openers, six areas to explore, signs that call for a closer look, and a note template.",
    "ethics-crosswalk.html": "An ethics codes crosswalk for therapists: each ACA Code standard cited in Co-op Mode lined up with the closest NASW Code of Ethics and APA Ethics Code standards.",
    "companion-guide-template.html": "A companion guide template for therapists: game basics, content and safety notes, mechanics mapped to skills with evidence labels, session ideas, cautions, and documentation language.",
    "games.html": "A searchable database of 179 video games for therapists: the skills each one can exercise, what it asks of players, the strengths it can point to, and content notes.",
    "glossary.html": "Key terms for game-informed therapy, with definitions, clinical context, and links to the modules that cover each one.",
    "progress.html": "Your progress through Co-op Mode, saved in this browser, with options to save it to a file or move it to another device.",
    "search.html": "Search every lesson and the glossary of Co-op Mode.",
    "capstone.html": "A capstone case for therapists: one adult client followed from intake to discharge, with questions at each stage and sample responses drawn from the course.",
    "references.html": "Every source cited in Co-op Mode in one alphabetical list, with links to the modules that cite each one.",
}
STEP_DESC = {
    "practice.html": "Practice scenarios for Module {n}: {t}. Choose a response and see why it works or doesn’t.",
    "check.html": "Knowledge check for Module {n}: {t}. Ten questions with explanations; 80% to pass.",
    "wrap-up.html": "Takeaways, reflection questions, and a return to the opening case for Module {n}: {t}.",
    "audit.html": "The self-assessment step for Module {n}: {t}.",
}


def describe(rel, ctx):
    if ctx.get("description"):
        return ctx["description"]
    if rel in PAGE_DESCRIPTIONS:
        return PAGE_DESCRIPTIONS[rel]
    m = ctx.get("m")
    name = rel.rsplit("/", 1)[-1]
    if m is not None:
        n, t = m["number"], m["title"]
        les = ctx.get("les")
        if les is not None and les.get("summary"):
            return f"Lesson {n}.{les['slug'].split('-')[-1]}: {les['summary']} Part of Module {n}, {t}."
        if name in STEP_DESC:
            return STEP_DESC[name].format(n=n, t=t)
        if name == "index.html":
            return f"Module {n} of Co-op Mode: {t}. {m.get('subtitle', '')}".strip()
    if rel.startswith("parts/") and ctx.get("title"):
        return f"{ctx['title']}: an introduction to this part of Co-op Mode."
    return None


def link_urls(html):
    """Make the bare URLs and DOIs in reference lists clickable (opening in the same tab)."""
    def rep(m):
        url = m.group(1)
        tail = ""
        while url and url[-1] in ".,;)":
            tail = url[-1] + tail
            url = url[:-1]
        return f'<a href="{url}">{url}</a>{tail}'
    return re.sub(r'(?<!href=")(?<!">)(https?://[^\s<"]+)', rep, html)


MOD_TITLES = {}  # module number -> title, for the references page
ALL_REFS = {}  # every reference entry across modules, keyed by DOI or normalized text


def render_references():
    """One alphabetical page of every source the modules cite, with the modules that cite it."""
    import unicodedata

    def sort_key(text):
        plain = unicodedata.normalize("NFKD", re.sub(r"[*_]", "", text)).encode("ascii", "ignore").decode()
        return plain.lower()

    groups = {}
    for r in sorted(ALL_REFS.values(), key=lambda r: sort_key(r["text"])):
        first = sort_key(r["text"])[:1].upper()
        groups.setdefault(first if first.isalpha() else "#", []).append(r)
    total = len(ALL_REFS)
    intro = (f"This page lists all {total} sources cited across Co-op Mode's modules, in alphabetical order. "
             "Each entry links to the modules that cite it. Each module's own reference list is on its wrap-up page.")
    lines = ["Jump to: " + " · ".join(f"[{L}](#refs-{L.lower()})" for L in groups), ""]
    for L, items in groups.items():
        lines.append(f"## {L} {{#refs-{L.lower()}}}")
        lines.append("")
        for r in items:
            ks = sorted(r["modules"])
            links = [f'<a href="modules/{k:02d}/index.html">Module {k}: {MOD_TITLES[k]}</a>' for k in ks]
            joined = links[0] if len(links) == 1 else (" and ".join(links) if len(links) == 2 else ", ".join(links[:-1]) + ", and " + links[-1])
            lines.append(r["text"])
            lines.append("")
            lines.append(f"<span class=\"ref-cited\">Cited in {joined}.</span>")
            lines.append("")
    # The list sits in .refs-page so the narration player skips it, like each module's reference list.
    body = md(intro, root="") + '<div class="refs-page">' + link_urls(md("\n".join(lines), root="")) + "</div>"
    render("page.html", "references.html", title="References", kicker="Reference", body=body, page_id="tool-references")


def render(template, rel, **ctx):
    depth = rel.count("/")
    root = "../" * depth
    ctx.setdefault("root", root)
    ctx.setdefault("page_url", SITE_URL + ("" if rel == "index.html" else rel))
    ctx["description"] = describe(rel, ctx)
    ctx.setdefault("noindex", HIDE_FROM_SEARCH or rel in ("404.html", "search.html") or template == "stub.html")
    if not ctx["noindex"]:
        SITEMAP.append(ctx["page_url"])
    html = env.get_template(template).render(**ctx)
    if template in LISTEN_REGIONS:
        html, needed = narration.annotate(html, LISTEN_REGIONS[template])
        NARRATION.update(needed)
    write(rel, html)


# Games database (content/games.txt). Skill themes group the free-text skills for the filter;
# a game gets every theme whose pattern matches its skills column.
SKILL_THEMES = [
    ("Frustration and distress tolerance", r"frustration|distress tolerance|setback|failure|failing|failed|retry|losing gracefully|losing together|recover"),
    ("Emotion regulation and calm", r"regulat|calm|self-sooth|compos|anxiety|panic|arousal|tilt|tension"),
    ("Facing fear", r"fear|exposure|startle|anxiety|approach versus avoidance|approaching feared"),
    ("Tolerating uncertainty", r"uncertain|ambigu|unknown|randomness|chance|variance|bad luck|open-ended|incomplete information|being stuck"),
    ("Behavioral activation and routine", r"behavioral activation|routine|daily|physical activity|movement|getting out|pacing"),
    ("Mindful attention and savoring", r"mindful|savor|attention|flow|awe|present|grounding|noticing|observation"),
    ("Grief, loss, and mortality", r"grief|loss|mortality|end-of-life|goodbye|regret|time ends|passage of time"),
    ("Connection and belonging", r"connection|belonging|community|friendship|found family|social|peer|shared play|family"),
    ("Communication and teamwork", r"communicat|team|cooperat|callouts|listening|coordination|partner|collaboration"),
    ("Relationships and repair", r"repair|relationship|attachment|approval|disapproval|trust|loyalty"),
    ("Boundaries and assertiveness", r"boundar|assertive"),
    ("Values and moral reasoning", r"values|moral|consequences|justification|complicity|truth|obligations"),
    ("Perspective-taking and empathy", r"perspective|empathy|compassion|theory of mind|kindness|holding space"),
    ("Self-compassion and self-reflection", r"self-compassion|self-talk|reflect|memory|shame|self-forgiveness|perfectionism|defusion|inner child|reparenting|internal voices|self-reflection"),
    ("Planning and problem solving", r"planning|goal|problem solving|strateg|systems thinking|decision|delegation|time management|risk|preparation|prioritiz|deductive|scarcity"),
    ("Persistence and mastery", r"persist|mastery|practice|incremental|repetition|patience|progress"),
    ("Creativity and play", r"creat|play\b|joy|imagin|humor|curiosity|surprise"),
    ("Identity and agency", r"identity|agency|self-reliance|self-direct|choosing a path|coming-of-age|autonomy|growing up"),
]
GAME_MODULES = {  # modules that discuss the game (three or more mentions, or a module's running example)
    "Elden Ring": [2, 5, 8, 22], "Stardew Valley": [21], "Animal Crossing": [22], "Disney Dreamlight Valley": [15],
    "Final Fantasy XIV": [3], "World of Warcraft": [6], "Celeste": [15], "Dragon Age": [6], "Mass Effect": [11],
    "Baldur's Gate 3": [17], "Red Dead Redemption 2": [11], "Tetris": [1, 2, 18], "Until Dawn": [18],
    "Hades II": [23], "The Last of Us Part II": [19], "It Takes Two": [20],
}


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def games_page(modules):
    cats, cur = [], None
    for line in (CONTENT / "games.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("# "):
            continue
        if line.startswith("## "):
            cur = {"name": line[3:].strip(), "games": []}
            cur["slug"] = slugify(cur["name"])
            cats.append(cur)
            continue
        cells = [c.strip() for c in line.split(" | ")]
        if len(cells) < 4 or cur is None:
            raise SystemExit(f"games.txt: can't read this line: {line}")
        name, skills, asks, strength = cells[:4]
        notes = [n.strip() for n in cells[4].split(";")] if len(cells) > 4 and cells[4] else []
        themes = [t for t, pat in SKILL_THEMES if re.search(pat, skills, re.I)]
        mods = [{"n": n, "title": modules[n]["title"], "href": f"modules/{n:02d}/index.html"}
                for n in GAME_MODULES.get(name, []) if n in modules]
        cur["games"].append(smarten({"name": name, "skills": skills, "asks": asks, "strength": strength,
                                     "notes": notes, "themes": themes}) | {"id": slugify(name), "mods": mods,
                                     "theme_slugs": " ".join(slugify(t) for t in themes)})
    total = sum(len(c["games"]) for c in cats)
    themes = [{"name": t, "slug": slugify(t)} for t, _ in SKILL_THEMES]
    render("games.html", "games.html", cats=cats, total=total, themes=themes, page_id="tool-games")


def reading_minutes(text):
    """Minutes for one screen, at an unhurried 150 words a minute."""
    return max(1, round(len(text.split()) / 150))


def reading_range(text):
    """A lesson's reading time as a range: a quick reader (220 wpm) to a careful one or listening (130 wpm)."""
    n = len(text.split())
    lo, hi = max(1, round(n / 220)), max(2, round(n / 130))
    return f"{lo} to {hi}" if hi > lo else str(lo)


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    shutil.copy(ROOT / "assets/img/favicon.ico", OUT / "favicon.ico")
    (OUT / ".nojekyll").write_text("")

    cur = yaml.safe_load((CONTENT / "curriculum.yml").read_text(encoding="utf-8"))
    site = cur["site"]
    env.globals["site"] = site
    env.globals["site_url"] = SITE_URL
    env.globals["author_url"] = AUTHOR_URL if SHOW_AUTHOR_LINK else None
    modules = {}
    for part in cur["parts"]:
        for m in part["modules"]:
            m["part"] = part
            m["slug"] = f"{m['number']:02d}"
            modules[m["number"]] = m
            MOD_TITLES[m["number"]] = m["title"]
            if m.get("live"):
                LIVE.add(m["number"])
    env.globals["parts"] = cur["parts"]

    # Home, author's note, part intros, glossary
    render("home.html", "index.html", hero=hero_svg(), page_id="home")
    def opt(name):
        f = CONTENT / name
        return f if f.exists() else None
    def course_hours():
        lo, hi = CAPSTONE_MINUTES
        for f in sorted((CONTENT / "modules").glob("*/module.yml")):
            nums = [int(x) for x in re.findall(r"\d+", yaml.safe_load(f.read_text(encoding="utf-8"))["time"])[:2]]
            lo, hi = lo + nums[0], hi + nums[1]
        return f"about {lo // 60} to {math.ceil(hi / 60)} hours"
    if opt("pages/start-here.md"):
        render("page.html", "start-here.html", title="Start Here", kicker="From Cort Craven",
               body=md(opt("pages/start-here.md").read_text(encoding="utf-8").replace("{{course_time}}", course_hours()), root=""), page_id="start",
               next_link={"href": "modules/01/index.html", "label": "Module 1: Why Games Belong in the Therapy Room"})
    if opt("pages/accessibility.md"):
        render("page.html", "accessibility.html", title="Accessibility Statement", kicker="About this site",
               body=md((CONTENT / "pages/accessibility.md").read_text(encoding="utf-8"), root=""), page_id="accessibility")
    if opt("pages/gaming-history-interview.md"):
        render("page.html", "gaming-history-interview.html", title="Gaming History Interview Guide", kicker="Practice tool",
               body=md(opt("pages/gaming-history-interview.md").read_text(encoding="utf-8"), root=""), page_id="tool-interview")
    if opt("pages/companion-guide-template.md"):
        render("page.html", "companion-guide-template.html", title="Companion Guide Template", kicker="Practice tool",
               body=md(opt("pages/companion-guide-template.md").read_text(encoding="utf-8"), root=""), page_id="tool-companion")
    if opt("pages/ethics-crosswalk.md"):
        render("page.html", "ethics-crosswalk.html", title="Ethics Codes Crosswalk", kicker="Reference",
               body=md(opt("pages/ethics-crosswalk.md").read_text(encoding="utf-8"), root=""), page_id="tool-crosswalk")
    if opt("pages/capstone.md"):
        render("page.html", "capstone.html", title="Capstone: Wren's Case", kicker="Capstone",
               body=md(opt("pages/capstone.md").read_text(encoding="utf-8"), root=""), page_id="capstone",
               next_link={"href": "progress.html", "label": "See your progress"})
    for part in cur["parts"]:
        p = CONTENT / f"pages/part-{part['number']}.md"
        part["has_intro"] = p.exists()
        if p.exists():
            render("page.html", f"parts/part-{part['number']}.html", title=f"Part {part['number']}: {part['title']}",
                   kicker=f"Modules {part['modules'][0]['number']}–{part['modules'][-1]['number']}",
                   body=md(p.read_text(encoding="utf-8"), root="../"), page_id="modules")
    gl = json.loads((CONTENT / "glossary.json").read_text(encoding="utf-8"))
    for e in gl["entries"]:
        e["letter"] = e["term"][0].upper()
        e["id"] = re.sub(r"[^a-z0-9]+", "-", e["term"].lower()).strip("-")
        for k in ("definition", "context"):
            if e.get(k):
                e[k + "_html"] = link_chapters(md_inline(e[k]), None, "")
        if e.get("see"):
            e["see_id"] = re.sub(r"[^a-z0-9]+", "-", e["see"].lower()).strip("-")
    letters = sorted({e["term"][0].upper() for e in gl["entries"]})
    render("glossary.html", "glossary.html", gl=gl, letters=letters, page_id="glossary",
           intro_html=[md_inline(x) for x in gl["intro"]], note_html=md_inline(gl["note"]))
    if opt("games.txt"):
        games_page(modules)
    audit_full = None

    # Modules
    live_order = [k for k, mm in modules.items()
                  if mm.get("live") and (CONTENT / "modules" / mm["slug"] / "module.yml").exists()]
    for n, m in modules.items():
        mdir = CONTENT / "modules" / m["slug"]
        base = f"modules/{m['slug']}/"
        if not (m.get("live") and (mdir / "module.yml").exists()):
            render("stub.html", base + "index.html", m=m, page_id="modules")
            continue
        data = smarten(yaml.safe_load((mdir / "module.yml").read_text(encoding="utf-8")))
        # An unquoted list item containing ": " parses as a one-key mapping; rejoin it into the sentence it was.
        def as_text(item, where):
            if isinstance(item, dict) and len(item) == 1:
                (k, v), = item.items()
                return f"{k}: {v}"
            if not isinstance(item, str):
                raise SystemExit(f"module {m['slug']}: an item in {where} isn't plain text: {item}")
            return item
        for key in ("objectives", "takeaways"):
            data[key] = [as_text(x, key) for x in data[key]]
        for sect in ("reflection", "case_return"):
            if data.get(sect):
                data[sect]["questions"] = [as_text(x, sect) for x in data[sect]["questions"]]
        # A comma in an unquoted {text: ...} flow mapping splits the answer into extra keys; stop instead of truncating it.
        for q in data["quiz"]["questions"] + [les["check"] for les in data["lessons"] if les.get("check")] + data["practice"]["scenarios"]:
            for o in q["options"]:
                extra = set(o) - {"text", "correct", "feedback", "best"}
                if extra:
                    raise SystemExit(f"module {m['slug']}: an answer was cut at a comma; quote it in module.yml: {o['text']}")
        # Stable shuffle so the right answer doesn't sit in a predictable position.
        groups = [q for q in data["quiz"]["questions"]] + [les["check"] for les in data["lessons"] if les.get("check")]
        groups += [{"prompt": s["setup"], "options": s["options"]} for s in data["practice"]["scenarios"]]
        for q in groups:
            random.Random("ba:" + q["prompt"]).shuffle(q["options"])
        steps = [{"slug": "index", "title": "Overview", "kind": "overview"}]
        for i, les in enumerate(data["lessons"], 1):
            text = (mdir / f"{les['slug']}.md").read_text(encoding="utf-8")
            les["minutes"] = reading_range(text)
            les["screens"] = []
            for k, chunk in enumerate(split_screens(text), 1):
                heads = re.findall(r"(?m)^#{2,3} (.+)$", chunk)
                les["screens"].append({
                    "n": k,
                    "title": md_inline(heads[0]) if heads else les["title"],
                    "minutes": reading_minutes(chunk),
                    "html": md(chunk, chapter=n, root="../../"),
                })
            les["n"] = i
            steps.append({"slug": les["slug"], "title": les["title"], "kind": "lesson", "n": i})
        if data.get("audit"):
            steps.append({"slug": "audit", "title": data["audit"].get("step_title", "Practice audit"), "kind": "audit"})
        steps += [{"slug": "practice", "title": "Practice scenarios", "kind": "practice"},
                  {"slug": "check", "title": "Knowledge check", "kind": "check"},
                  {"slug": "wrap-up", "title": "Reflect and wrap up", "kind": "wrap"}]
        for i, s in enumerate(steps):
            s["prev"] = steps[i - 1] if i else None
            s["next"] = steps[i + 1] if i + 1 < len(steps) else None
        # the wrap-up leads on to the next live module, or to the progress page after the last one
        later = [k for k in live_order if k > n]
        if later:
            nm = modules[later[0]]
            steps[-1]["next"] = {"slug": f"../{nm['slug']}/index", "title": f"Module {nm['number']}: {nm['title']}"}
        else:
            steps[-1]["next"] = {"slug": "../../capstone", "title": "Capstone: Wren's Case"}
        refs = (mdir / "references.md").read_text(encoding="utf-8") if (mdir / "references.md").exists() else ""
        for entry in [x.strip() for x in refs.split("\n\n") if x.strip()]:
            doi = re.search(r"doi\.org/(\S+)", entry)
            key = doi.group(1).lower().rstrip(".") if doi else re.sub(r"\s+", " ", re.sub(r"[*_]", "", entry)).lower().rstrip(".")
            ALL_REFS.setdefault(key, {"text": entry, "modules": []})
            if n not in ALL_REFS[key]["modules"]:
                ALL_REFS[key]["modules"].append(n)
        if data.get("updated"):
            d = datetime.date.fromisoformat(str(data["updated"]))
            data["updated_text"] = f"{d.strftime('%B')} {d.day}, {d.year}"
        ctx = dict(m=m, data=data, steps=steps, page_id="modules", mkey=m["slug"])
        render("module_index.html", base + "index.html", step=steps[0], **ctx)
        for les, s in zip(data["lessons"], steps[1:]):
            render("lesson.html", base + f"{les['slug']}.html", step=s, les=les, **ctx)
        sp = {s["slug"]: s for s in steps}
        if "audit" in sp:
            au = data["audit"]
            variants = [{"key": "office", "label": "Physical office", "aid": f"m{m['number']}",
                         "domains": au["domains"], "full_href": "../../practice-audit.html"}]
            if au.get("telehealth"):
                import copy
                th = au["telehealth"]
                tdoms = copy.deepcopy(au["domains"])
                tdoms[th["domain"] - 1] = {"title": th["title"], "items": th["items"]}
                for ch in th.get("item_changes") or []:
                    tdoms[ch["domain"] - 1]["items"][ch["item"] - 1] = ch["text"]
                variants.append({"key": "tele", "label": "Telehealth only", "aid": f"m{m['number']}-tele",
                                 "domains": tdoms, "full_href": "../../practice-audit-telehealth.html"})
            render("audit_step.html", base + "audit.html", step=sp["audit"], full=audit_full, variants=variants, **ctx)
        render("practice.html", base + "practice.html", step=sp["practice"], **ctx)
        render("check.html", base + "check.html", step=sp["check"], **ctx)
        render("wrapup.html", base + "wrap-up.html", step=sp["wrap-up"],
               refs_html=link_urls(md(refs)), closing_html=link_chapters(markdown.markdown(data["closing"]), n, "../../"), **ctx)
        m["steps"] = [f"{m['slug']}/{s['slug']}" for s in steps if s["kind"] != "overview"]
        m["step_titles"] = {f"{m['slug']}/{s['slug']}": (f"Lesson {n}.{s['n']}: {s['title']}" if s["kind"] == "lesson" else s["title"])
                            for s in steps if s["kind"] != "overview"}
    render_references()
    render("progress.html", "progress.html", page_id="progress",
           live_modules=[m for m in modules.values() if m.get("steps")])
    # step keys for home-page progress bars
    write("assets/js/curriculum.js", "window.BA_STEPS=" + json.dumps(
        {m["slug"]: m.get("steps", []) for m in modules.values() if m.get("steps")}) + ";"
          + "window.BA_TITLES=" + json.dumps(
        {k: smart(v) for m in modules.values() for k, v in m.get("step_titles", {}).items()}, ensure_ascii=False) + ";"
          + "window.BA_MODS=" + json.dumps(
        {m["slug"]: m["title"] for m in modules.values() if m.get("steps")}, ensure_ascii=False) + ";")
    # narration: what needs audio, and which audio exists
    write("narration-needed.json", json.dumps(NARRATION, ensure_ascii=False, indent=0))
    have = sorted(p.stem for p in (ROOT / "assets" / "audio").glob("*.mp3"))
    write("assets/js/audio-index.js", "window.BA_AUDIO=" + json.dumps(have) + ";")
    # Search engines: sitemap and robots.txt
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url><loc>{u}</loc></url>\n" for u in SITEMAP) + "</urlset>\n")
    if HIDE_FROM_SEARCH:
        write("robots.txt", "User-agent: *\nAllow: /\n")
    else:
        write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n")

    # Site search (search.html reads the index built from the finished pages) and the 404 page
    render("search.html", "search.html", page_id="search")
    render("404.html", "404.html", page_id="404", root="/")
    import importlib.util
    spec = importlib.util.spec_from_file_location("search_index", ROOT / "tools/search_index.py")
    si = importlib.util.module_from_spec(spec); spec.loader.exec_module(si)
    n_entries, size = si.build(OUT, {m["number"]: m["title"] for p in cur["parts"] for m in p["modules"]})
    print(f"Search index: {n_entries} entries, {size // 1024} KB")
    covered = sum(1 for k in NARRATION if k in set(have))
    print(f"Narration: {covered} of {len(NARRATION)} blocks have audio")
    print(f"Built {sum(1 for _ in OUT.rglob('*.html'))} pages into {OUT}")


if __name__ == "__main__":
    build()
    if "--serve" in sys.argv:
        import functools
        import http.server
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
        print("Serving at http://localhost:8000")
        http.server.ThreadingHTTPServer(("", 8000), handler).serve_forever()
