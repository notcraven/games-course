"""Render the link-preview image (assets/img/og-image.png, 1200x630) from the home page hero art.

Run after changing the course name, tagline, or hero art:
    python tools/make_og_image.py
Needs Playwright with Chromium (see tools/checks/README.md).
"""
import asyncio
import pathlib

from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img" / "og-image.png"

TEMPLATE = '<!DOCTYPE html><html><head><meta charset="utf-8"><style>\n@font-face{font-family:Bangers;src:url(%%FONTS%%bangers-latin-400-normal.woff2)}\n@font-face{font-family:Atk;font-weight:400;src:url(%%FONTS%%atkinson-hyperlegible-next-latin-400-normal.woff2)}\n@font-face{font-family:Atk;font-weight:700;src:url(%%FONTS%%atkinson-hyperlegible-next-latin-700-normal.woff2)}\nhtml,body{margin:0}\n.card{width:1200px;height:630px;box-sizing:border-box;position:relative;overflow:hidden;\n background:#7B4AE2 radial-gradient(#141414 1.6px,transparent 1.8px) 0 0/14px 14px;\n display:grid;grid-template-columns:560px 480px;gap:40px;align-items:center;padding:0 56px 0 64px;border-bottom:14px solid #FFD83B}\n.card::before{content:"";position:absolute;inset:0;background:radial-gradient(#141414 1.6px,transparent 1.8px) 0 0/14px 14px;opacity:.0}\n.tag{display:inline-block;font:700 22px/1 Atk,sans-serif;letter-spacing:.08em;text-transform:uppercase;background:#FFD83B;color:#141414;padding:10px 16px;border:4px solid #141414;box-shadow:6px 6px 0 #141414;transform:rotate(-2deg)}\nh1{font:400 112px/.9 Bangers,Impact,sans-serif;color:#FFF8E7;margin:30px 0 26px;letter-spacing:2px;text-shadow:6px 6px 0 #141414;-webkit-text-stroke:3px #141414;paint-order:stroke fill}\np{font:700 30px/1.3 Atk,sans-serif;color:#FFF8E7;margin:0;text-shadow:2px 2px 0 #141414;max-width:560px}\n.url{font:700 22px/1 Atk,sans-serif;color:#141414;background:#FFF8E7;display:inline-block;padding:8px 14px;border:4px solid #141414;margin-top:30px;box-shadow:5px 5px 0 #141414}\nsvg{width:480px;height:auto;display:block}\n</style></head><body><div class="card"><div>\n<span class="tag">A free course for therapists</span>\n<h1>Game World<br>Therapy</h1>\n<p>Evidence-based skills through the video games clients already play</p>\n<span class="url">games.creativemodecounseling.com</span>\n</div>%%SVG%%</div></body></html>'


def hero_svg():
    src = (ROOT / "build.py").read_text(encoding="utf-8")
    ns = {}
    exec(src[src.index("def hero_svg"):src.index("def smart(")], ns)
    return ns["hero_svg"]()


async def main():
    html = TEMPLATE.replace("%%FONTS%%", (ROOT / "assets" / "fonts").as_uri() + "/").replace("%%SVG%%", hero_svg())
    tmp = ROOT / "_og_tmp.html"
    tmp.write_text(html, encoding="utf-8")
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page(viewport={"width": 1200, "height": 630})
            await page.goto(tmp.as_uri())
            await page.evaluate("document.fonts.ready")
            await page.wait_for_timeout(300)
            await page.locator(".card").screenshot(path=str(OUT))
            await browser.close()
    finally:
        tmp.unlink(missing_ok=True)
    print("wrote", OUT.relative_to(ROOT))


asyncio.run(main())
