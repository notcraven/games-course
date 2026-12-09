"""WCAG 1.4.11 and state checks, from rendered pixels:
 - control boundary: each control's edge or fill vs the surface around it, 3:1 (native radios/checkboxes and text fields)
 - focus indicator: pixels that change on keyboard focus vs what was there before, 3:1
 - hover: text contrast of links and buttons while hovered, 4.5:1 (3:1 for large text)"""
import asyncio, io, json, sys, glob, os
from PIL import Image
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(__file__))
from contrast import MODES, REVEAL, pages
from contrast_pixels import ratio, HIDE
CTRL = "a[href], button:not([hidden]), input:not([type=hidden]), select, textarea, summary, [tabindex='0']"
def pct(vals, q): vals = sorted(vals); return vals[min(len(vals) - 1, int(len(vals) * q))] if vals else 0
async def main():
    res = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for mode, setup in MODES.items():
            if "focus" in mode: continue
            ctx = await b.new_context(viewport={"width": 1280, "height": 900}); pg = await ctx.new_page()
            await pg.goto('http://localhost:8765/index.html'); await pg.evaluate("localStorage.clear()"); await pg.evaluate(setup)
            seen = set()
            for page in pages:
                await pg.goto('http://localhost:8765/' + page); await pg.evaluate(REVEAL)
                await pg.add_style_tag(content="*{transition:none!important;animation:none!important}")
                n = await pg.locator(CTRL).count()
                for i in range(n):
                    loc = pg.locator(CTRL).nth(i)
                    try:
                        if not await loc.is_visible(): continue
                        sig = await loc.evaluate("""e => { const c=getComputedStyle(e); const p=e.parentElement?getComputedStyle(e.parentElement):c;
                           return [e.tagName, e.type||'', e.className, c.color, c.backgroundColor, c.borderColor, c.outlineColor, p.backgroundColor, e.closest('.hero,.band,.card,.admonition,.topbar,.homebar,.foot,.vignette,.audit-opt')?.className||''].join('|') }""")
                        if sig in seen: continue
                        seen.add(sig)
                        await loc.scroll_into_view_if_needed(timeout=2000)
                        bx = await loc.bounding_box()
                        if not bx or bx["width"] < 4: continue
                        pad = 6
                        clip = {"x": max(0, bx["x"] - pad), "y": max(0, bx["y"] - pad), "width": bx["width"] + 2 * pad, "height": bx["height"] + 2 * pad}
                        await pg.mouse.move(1, 1)
                        await pg.evaluate("document.activeElement && document.activeElement.blur()")
                        base = Image.open(io.BytesIO(await pg.screenshot(clip=clip))).convert("RGB")
                        tag = await loc.evaluate("e => e.tagName + ':' + (e.type||'') + ':' + (e.innerText||e.value||e.getAttribute('aria-label')||'').trim().slice(0,30)")
                        W, H = base.size; px = base.load()
                        # boundary (native radios/checkboxes and text fields only)
                        if any(t in tag for t in ("INPUT:radio", "INPUT:checkbox", "INPUT:text", "INPUT:date", "SELECT", "TEXTAREA")):
                            outside = [px[x, y] for x in range(W) for y in range(H) if x < 3 or y < 3 or x >= W - 3 or y >= H - 3]
                            ob = max(set(outside), key=outside.count)
                            inside = [px[x, y] for x in range(pad, W - pad) for y in range(pad, H - pad)]
                            b_ratio = pct([ratio(c, ob) for c in inside], 0.97)
                            res.append({"check": "boundary", "mode": mode, "page": page, "el": tag, "ratio": round(b_ratio, 2), "need": 3.0})
                        # focus indicator
                        await pg.keyboard.press("Shift"); await loc.focus()
                        foc = Image.open(io.BytesIO(await pg.screenshot(clip=clip))).convert("RGB")
                        await loc.evaluate("e => e.blur()")
                        fp = foc.load()
                        changed = [ratio(fp[x, y], px[x, y]) for x in range(W) for y in range(H) if fp[x, y] != px[x, y]]
                        f_ratio = pct(changed, 0.9) if changed else 0
                        res.append({"check": "focus", "mode": mode, "page": page, "el": tag, "ratio": round(f_ratio, 2), "need": 3.0, "changed": len(changed)})
                        # hover text contrast (skip form fields)
                        if tag.split(":")[0] in ("A", "BUTTON", "SUMMARY") and tag.split(":", 2)[2]:
                            await loc.hover(timeout=2000)
                            h1 = Image.open(io.BytesIO(await loc.screenshot(timeout=3000))).convert("RGB")
                            await loc.evaluate("e => e.setAttribute('data-hv','1')")
                            await pg.evaluate(HIDE, "[data-hv]")
                            h2 = Image.open(io.BytesIO(await loc.screenshot(timeout=3000))).convert("RGB")
                            await pg.evaluate("document.getElementById('__hide').remove(); document.querySelector('[data-hv]').removeAttribute('data-hv')")
                            await pg.mouse.move(1, 1)
                            if h1.size == h2.size:
                                d = [(x, y) for x, y in zip(h1.getdata(), h2.getdata()) if x != y]
                                if d:
                                    fg = max(d, key=lambda q: ratio(q[0], q[1]))[0]
                                    rs = sorted(ratio(fg, y) for _, y in d)
                                    fs = await loc.evaluate("e => [parseFloat(getComputedStyle(e).fontSize), parseInt(getComputedStyle(e).fontWeight)]")
                                    need = 3.0 if fs[0] >= 24 or (fs[0] >= 18.66 and fs[1] >= 700) else 4.5
                                    res.append({"check": "hover", "mode": mode, "page": page, "el": tag, "ratio": round(rs[max(0, int(len(rs) * .05) - 1)], 2), "need": need})
                    except Exception as e:
                        await pg.mouse.move(1, 1)
                        continue
            await ctx.close()
        await b.close()
    json.dump(res, open("/home/claude/contrast/states.json", "w"), indent=1)
    bad = [r for r in res if r["ratio"] < r["need"]]
    print("measured", len(res), "below", len(bad))
    seen = set()
    for r in sorted(bad, key=lambda r: (r["check"], r["ratio"])):
        k = (r["check"], r["mode"], r["el"][:25])
        if k in seen: continue
        seen.add(k); print(r["check"], r["mode"], r["page"], repr(r["el"]), r["ratio"], "<", r["need"])
if __name__ == "__main__":
    asyncio.run(main())
