"""Full WCAG 2.1 AA contrast sweep: every page, every theme, hidden states revealed.
Reports axe color-contrast violations and every 'needs review' item (text over images/gradients),
which plain axe runs don't fail on."""
import asyncio, glob, json, os, sys
from playwright.async_api import async_playwright
SITE = os.path.join(os.path.dirname(__file__), "..", "..", "_site")
src = open('/tmp/node_modules/axe-core/axe.min.js').read()
pages = sorted(os.path.relpath(p, SITE) for p in glob.glob(SITE + "/**/*.html", recursive=True))
MODES = {
  "dark": "localStorage.setItem('gwt-view',JSON.stringify('all'))",
  "light": "localStorage.setItem('gwt-view',JSON.stringify('all'));localStorage.setItem('gwt-reading',JSON.stringify({theme:'light'}))",
  "dark-focus": "localStorage.setItem('gwt-view',JSON.stringify('all'));localStorage.setItem('gwt-reading',JSON.stringify({focus:'on'}))",
  "light-focus": "localStorage.setItem('gwt-view',JSON.stringify('all'));localStorage.setItem('gwt-reading',JSON.stringify({theme:'light',focus:'on'}))",
}
REVEAL = """() => {
  document.querySelectorAll('main [hidden], .fb, .audit-yours, [data-show-all], .q-result, .quiz-result').forEach(e => e.hidden = false);
  document.querySelectorAll('details').forEach(d => d.open = true);
  document.querySelectorAll('.audit-band').forEach(b => b.classList.add('is-yours'));
  const rs = document.querySelector('[data-rs-toggle], .rs-toggle, #rs-btn'); if (rs) rs.click();
}"""
async def main():
    out = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for mode, setup in MODES.items():
            ctx = await b.new_context(viewport={"width": 1280, "height": 900}); pg = await ctx.new_page()
            await pg.goto('http://localhost:8765/index.html'); await pg.evaluate("localStorage.clear()"); await pg.evaluate(setup)
            for path in pages:
                await pg.goto('http://localhost:8765/' + path)
                await pg.evaluate(REVEAL); await pg.wait_for_timeout(50)
                await pg.add_script_tag(content=src)
                r = await pg.evaluate("""axe.run({runOnly:['color-contrast']}).then(r => ({
                  v: r.violations.flatMap(v => v.nodes.map(n => ({t: n.target.join(' '), m: n.any[0] && n.any[0].message, d: n.any[0] && n.any[0].data}))),
                  i: r.incomplete.flatMap(v => v.nodes.map(n => ({t: n.target.join(' '), m: n.any[0] && n.any[0].message, d: n.any[0] && n.any[0].data})))}))""")
                for k in ("v", "i"):
                    for n in r[k]:
                        out.append({"mode": mode, "page": path, "kind": "FAIL" if k == "v" else "REVIEW", **n})
            await ctx.close()
        await b.close()
    json.dump(out, open("/home/claude/contrast/axe.json", "w"), indent=1)
    fails = [o for o in out if o["kind"] == "FAIL"]
    print("pages", len(pages), "fails", len(fails), "review", len(out) - len(fails))
if __name__ == "__main__":
    asyncio.run(main())
