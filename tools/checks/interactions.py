import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={'width':1280,'height':900})
        pg=await ctx.new_page(); errs=[]
        pg.on('pageerror',lambda e: errs.append(str(e)))
        base='http://localhost:8765/'
        await pg.goto(base+'modules/01/lesson-4.html#s7')
        await pg.screenshot(path='/tmp/gwt-shots-l4-full.png',full_page=True)
        # quick check wrong answer
        await pg.click('.qcheck .opt:nth-of-type(1)'); await pg.click('.qcheck button[type=submit]')
        await pg.click('[data-complete]')
        el=await pg.query_selector('.qcheck'); await el.screenshot(path='/tmp/gwt-shots-qcheck.png')
        # practice
        await pg.goto(base+'modules/01/practice.html')
        await pg.click('section.scenario >> nth=0 >> .opt >> nth=2'); await pg.click('section.scenario >> nth=0 >> button[type=submit]')
        el=await pg.query_selector('section.scenario'); await el.screenshot(path='/tmp/gwt-shots-practice.png')
        # quiz: answer all correct except one
        await pg.goto(base+'modules/01/check.html')
        qs=await pg.query_selector_all('[data-qz]')
        for i,q in enumerate(qs):
            sel='input[data-correct]' if i else 'input:not([data-correct])'
            inp=await q.query_selector(sel); await inp.check()
        await pg.click('.quiz-foot button[type=submit]'); await pg.wait_for_timeout(200)
        await pg.screenshot(path='/tmp/gwt-shots-quiz.png')
        print('result:', await pg.inner_text('.quiz-result'))
        # wrapup notes
        await pg.goto(base+'modules/01/wrap-up.html')
        await pg.fill('#rq1','Mostly from media.'); await pg.wait_for_timeout(700)
        print('status:', await pg.inner_text('.rq-status'))
        await pg.reload(); print('persist:', await pg.input_value('#rq1'))
        await pg.goto(base+'modules/01/index.html')
        print('prog:', await pg.inner_text('[data-progress-text]'), '|', await pg.inner_text('[data-resume-module]'))
        await pg.screenshot(path='/tmp/gwt-shots-ov-after.png')
        await pg.goto(base+'glossary.html'); await pg.fill('#gl-q','binding'); await pg.wait_for_timeout(100)
        print('gl:', await pg.inner_text('[data-gl-count]'))
        await pg.screenshot(path='/tmp/gwt-shots-gl.png')
        await pg.goto(base+'index.html'); 
        print('home cta:', await pg.inner_text('[data-resume]'))
        el=await pg.query_selector('#curriculum'); await el.screenshot(path='/tmp/gwt-shots-curr.png')
        print('errors',errs)
        await b.close()
asyncio.run(main())
