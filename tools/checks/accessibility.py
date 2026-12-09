"""Accessibility audit: axe-core on every page the build produces, in four reading setups.

Builds nothing itself. Run after `python build.py`:

    python tools/checks/accessibility.py              # every page in _site
    python tools/checks/accessibility.py modules/21   # only pages whose path starts with modules/21
    python tools/checks/accessibility.py --quick      # one setup (default dark) instead of four

It serves _site on its own local port, so there's nothing to start or restart first.
Exits with status 1 if axe reports any violation, so it can gate a push.

axe-core is found at --axe PATH, the AXE_PATH environment variable, ./node_modules/axe-core,
or /tmp/node_modules/axe-core (from `npm install --prefix /tmp axe-core@4`).
"""
import argparse
import asyncio
import functools
import http.server
import os
import pathlib
import socketserver
import sys
import threading

from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / "_site"
RULES = ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa", "best-practice"]

# Each setup is (label, color scheme, script run once before the pages are visited).
SETUPS = [
    ("dark, default settings", "dark", "localStorage.clear()"),
    ("light theme", "light", "localStorage.clear();localStorage.setItem('gwt-reading',JSON.stringify({theme:'light'}))"),
    ("dark, whole-lesson view, largest text and spacing, focus mode", "dark",
     "localStorage.clear();localStorage.setItem('gwt-view',JSON.stringify('all'));"
     "localStorage.setItem('gwt-reading',JSON.stringify({size:'xl',spacing:'xl',width:'sm',focus:'on'}))"),
    ("light, whole-lesson view, focus mode", "light",
     "localStorage.clear();localStorage.setItem('gwt-view',JSON.stringify('all'));"
     "localStorage.setItem('gwt-reading',JSON.stringify({theme:'light',focus:'on'}))"),
]


def find_axe(explicit):
    for cand in [explicit, os.environ.get("AXE_PATH"),
                 ROOT / "node_modules" / "axe-core" / "axe.min.js",
                 pathlib.Path("/tmp/node_modules/axe-core/axe.min.js")]:
        if cand and pathlib.Path(cand).is_file():
            return pathlib.Path(cand).read_text(encoding="utf-8")
    sys.exit("axe-core not found. Run `npm install --prefix /tmp axe-core@4`, or pass --axe PATH.")


def serve(directory):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=str(directory))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}/"


async def audit(browser, base, pages, axe, label, scheme, setup):
    ctx = await browser.new_context(color_scheme=scheme, viewport={"width": 1280, "height": 900})
    page = await ctx.new_page()
    await page.goto(base + "index.html")
    await page.evaluate(setup)
    found = 0
    for path in pages:
        await page.goto(base + path)
        await page.add_script_tag(content=axe)
        result = await page.evaluate(
            "rules => axe.run({runOnly: rules}).then(r => r.violations.map(v =>"
            " [v.id, v.impact, v.nodes.length, v.nodes[0].target.join(' ')]))", RULES)
        for rule, impact, count, target in result:
            print(f"  [{label}] {path}: {rule} ({impact}, {count} element{'s' if count != 1 else ''}) at {target}")
            found += 1
    await ctx.close()
    return found


async def keyboard_check(browser, base):
    """Tab to a lesson's Next button, press Enter, and confirm focus moves to the new section."""
    page = await browser.new_page()
    for lesson in sorted(SITE.glob("modules/*/lesson-*.html")):
        await page.goto(base + lesson.relative_to(SITE).as_posix())
        # use the first lesson with more than one section, where Next is showing
        if await page.evaluate("[...document.querySelectorAll('[data-step-next]')].some(e => e.offsetParent !== null)"):
            break
    else:
        await page.close()
        return 0
    for _ in range(80):
        await page.keyboard.press("Tab")
        if await page.evaluate("document.activeElement.matches('[data-step-next]')"):
            break
    else:
        print("  keyboard: couldn't reach the Next button with Tab")
        return 1
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(150)
    ok = await page.evaluate("!!document.activeElement.closest('[data-screen]')")
    await page.close()
    if not ok:
        print("  keyboard: focus didn't move into the next section after pressing Next")
        return 1
    return 0


async def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prefix", nargs="*", help="only check pages whose path starts with one of these")
    ap.add_argument("--quick", action="store_true", help="run the default dark setup only")
    ap.add_argument("--axe", help="path to axe.min.js")
    args = ap.parse_args()

    if not (SITE / "index.html").is_file():
        sys.exit("No _site build found. Run `python build.py` first.")
    pages = sorted(p.relative_to(SITE).as_posix() for p in SITE.rglob("*.html"))
    if args.prefix:
        pages = [p for p in pages if any(p.startswith(x.strip("/")) for x in args.prefix)]
    if not pages:
        sys.exit("No pages matched.")
    axe = find_axe(args.axe)
    setups = SETUPS[:1] if args.quick else SETUPS

    httpd, base = serve(SITE)
    total = 0
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            for label, scheme, setup in setups:
                n = await audit(browser, base, pages, axe, label, scheme, setup)
                print(f"{label}: {len(pages)} pages, {n} violation{'s' if n != 1 else ''}")
                total += n
            total += await keyboard_check(browser, base)
            await browser.close()
    finally:
        httpd.shutdown()
    print(f"\nTotal: {total} problem{'s' if total != 1 else ''} across {len(pages)} pages and {len(setups)} setup{'s' if len(setups) != 1 else ''}.")
    sys.exit(1 if total else 0)


asyncio.run(main())
