"""Pixel-level contrast for text axe can't judge (halftone dots, gradients, shadows, overlaps).
For each element: screenshot with text, screenshot with text made transparent, and compare the
core glyph colour with the actual background pixels behind the glyphs (worst 5%)."""
import asyncio, io, json, sys, collections
from PIL import Image
from playwright.async_api import async_playwright
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from contrast import MODES, REVEAL
def lum(c):
    def ch(v):
        v /= 255; return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c[:3]; return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)
def ratio(a, b):
    la, lb = lum(a), lum(b); hi, lo = max(la, lb), min(la, lb); return (hi + 0.05) / (lo + 0.05)
HIDE = """(sel) => { const st = document.createElement('style'); st.id='__hide';
  st.textContent = sel + ', ' + sel + ' * {color: transparent !important; -webkit-text-stroke-color: transparent !important; text-shadow: none !important; text-decoration-color: transparent !important; caret-color: transparent !important}';
  document.head.appendChild(st); }"""
async def main():
    items = json.load(open("/home/claude/contrast/axe.json"))
    todo = collections.OrderedDict()
    for it in items:
        if it["kind"] == "REVIEW": todo.setdefault((it["mode"], it["page"]), []).append(it["t"])
    results, seen = [], {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for mode, setup in MODES.items():
            ctx = await b.new_context(viewport={"width": 1280, "height": 900}); pg = await ctx.new_page()
            await pg.goto('http://localhost:8765/index.html'); await pg.evaluate("localStorage.clear()"); await pg.evaluate(setup)
            for (m, page), sels in todo.items():
                if m != mode: continue
                await pg.goto('http://localhost:8765/' + page); await pg.evaluate(REVEAL)
                await pg.add_style_tag(content="*{transition:none!important;animation:none!important}")
                for sel in dict.fromkeys(sels):
                    loc = pg.locator(sel).first
                    try:
                        sig = await loc.evaluate("""e => { const cs=getComputedStyle(e); let a=e, bg='';
                          while(a){const s=getComputedStyle(a); if(s.backgroundImage!=='none'||s.backgroundColor!=='rgba(0, 0, 0, 0)'){bg=s.backgroundColor+s.backgroundImage; break;} a=a.parentElement;}
                          return [cs.color, cs.fontSize, cs.fontWeight, bg, cs.opacity, cs.textShadow, e.closest('[class]')?.className||''].join('|') }""")
                        key = (mode, sig)
                        if key in seen: continue
                        await loc.scroll_into_view_if_needed(timeout=2000)
                        box = await loc.bounding_box()
                        if not box or box["width"] < 2 or box["height"] < 2: continue
                        shot1 = Image.open(io.BytesIO(await loc.screenshot(timeout=3000))).convert("RGB")
                        await pg.evaluate(HIDE, sel)
                        shot2 = Image.open(io.BytesIO(await loc.screenshot(timeout=3000))).convert("RGB")
                        await pg.evaluate("document.getElementById('__hide').remove()")
                    except Exception as e:
                        continue
                    if shot1.size != shot2.size: continue
                    a, c = list(shot1.getdata()), list(shot2.getdata())
                    diffs = [(x, y) for x, y in zip(a, c) if x != y]
                    if not diffs: seen[key] = None; continue
                    fg = max(diffs, key=lambda d: ratio(d[0], d[1]))[0]
                    rs = sorted(ratio(fg, y) for x, y in diffs)
                    worst = rs[max(0, int(len(rs) * 0.05) - 1)]
                    info = await loc.evaluate("e => [parseFloat(getComputedStyle(e).fontSize), parseInt(getComputedStyle(e).fontWeight), (e.innerText||'').trim().slice(0,50)]")
                    large = info[0] >= 24 or (info[0] >= 18.66 and info[1] >= 700)
                    need = 3.0 if large else 4.5
                    r = {"mode": mode, "page": page, "sel": sel, "ratio": round(worst, 2), "need": need, "text": info[2], "fg": fg, "sig": sig[:160]}
                    seen[key] = r; results.append(r)
            await ctx.close()
        await b.close()
    json.dump(results, open("/home/claude/contrast/pixels.json", "w"), indent=1)
    bad = [r for r in results if r["ratio"] < r["need"]]
    print("measured", len(results), "below threshold", len(bad))
    for r in sorted(bad, key=lambda r: r["ratio"]): print(r["mode"], r["page"], r["sel"][-60:], r["ratio"], "<", r["need"], repr(r["text"][:40]), r["fg"])
if __name__ == "__main__":
    asyncio.run(main())
