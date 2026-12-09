import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':1280,'height':900}); pg=await ctx.new_page()
        errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        base='http://localhost:8765/modules/01/lesson-4.html'
        await pg.goto(base)
        vis=lambda: pg.evaluate("[...document.querySelectorAll('[data-screen]')].filter(s=>!s.hidden).map(s=>s.dataset.screen)")
        print('visible at start',await vis(), 'end hidden', await pg.evaluate("document.querySelector('[data-lesson-end]').hidden"))
        print('label', await pg.inner_text('[data-step-label]'))
        await pg.screenshot(path='/tmp/gwt-shots-step1.png')
        await pg.click('[data-step-next]'); await pg.click('[data-step-next]')
        print('after 2 next',await vis(), await pg.inner_text('[data-step-label]'), 'hash', await pg.evaluate('location.hash'), 'focused', await pg.evaluate("document.activeElement.id"))
        await pg.click('[data-toc] > summary'); await pg.click('[data-goto="7"]')
        print('jump 7',await vis(),'end hidden',await pg.evaluate("document.querySelector('[data-lesson-end]').hidden"),'next hidden',await pg.evaluate("document.querySelector('[data-step-next]').hidden"))
        await pg.screenshot(path='/tmp/gwt-shots-step7.png',full_page=True)
        await pg.click('[data-view="all"]')
        print('all view', len(await vis()))
        await pg.reload(); print('reload remembers all', len(await vis()))
        await pg.click('[data-view="step"]'); await pg.reload(); print('reload remembers pos', await vis())
        # reading settings
        await pg.click('[data-rs-toggle]'); await pg.screenshot(path='/tmp/gwt-shots-rs.png')
        await pg.click('text=Larger'); await pg.click('text=Loose'); await pg.check('input[name=rs-focus]')
        print('attrs', await pg.evaluate("[...document.documentElement.attributes].map(a=>a.name+'='+a.value).join(' ')"))
        await pg.keyboard.press('Escape'); print('panel hidden after esc', await pg.evaluate("document.getElementById('rs-panel').hidden"))
        await pg.goto('http://localhost:8765/modules/01/lesson-2.html'); await pg.wait_for_timeout(200)
        print('persist', await pg.evaluate("document.documentElement.getAttribute('data-rs-size')"), 'focus el', await pg.evaluate("document.querySelectorAll('.is-focus').length"))
        await pg.screenshot(path='/tmp/gwt-shots-focus.png')
        print('errors',errs); await b.close()
asyncio.run(main())
