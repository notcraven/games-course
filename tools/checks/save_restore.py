import asyncio, json
from playwright.async_api import async_playwright
B='http://localhost:8765/'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]
        ctx=await b.new_context(accept_downloads=True, viewport={'width':1280,'height':900}); pg=await ctx.new_page()
        pg.on('pageerror',lambda e: errs.append(str(e)))
        # make some progress
        await pg.goto(B+'modules/01/lesson-1.html#s6'); await pg.click('[data-complete]')
        await pg.goto(B+'modules/01/wrap-up.html'); await pg.fill('#rq1','private reflection'); await pg.wait_for_timeout(700)
        await pg.goto(B+'progress.html')
        print('summary:', await pg.inner_text('[data-progress-text="01"]'))
        async with pg.expect_download() as d: await pg.click('[data-pp-save]')
        dl=await d.value; path='/tmp/pp-test.json'; await dl.save_as(path)
        print('file:', dl.suggested_filename, '| status:', await pg.inner_text('[data-pp-save-status]'))
        print('keys in file:', sorted(json.load(open(path))['data'].keys()))
        await pg.screenshot(path='/tmp/gwt-shots-pp.png', full_page=True)
        # clear (two clicks)
        await pg.click('[data-pp-clear]'); await pg.click('[data-pp-clear]'); await pg.wait_for_load_state()
        print('after clear:', await pg.inner_text('[data-progress-text="01"]'), '|', await pg.inner_text('[data-pp-clear-status]'))
        # bad file
        open('/tmp/bad.json','w').write('{"hello":1}')
        await pg.set_input_files('[data-pp-file]','/tmp/bad.json'); await pg.wait_for_timeout(200)
        print('bad file:', await pg.inner_text('[data-pp-restore-status]'))
        # restore in a brand-new browser context (another device)
        ctx2=await b.new_context(viewport={'width':390,'height':844}); pg2=await ctx2.new_page()
        pg2.on('pageerror',lambda e: errs.append(str(e)))
        await pg2.goto(B+'progress.html')
        await pg2.set_input_files('[data-pp-file]',path); await pg2.wait_for_timeout(300)
        print('preview:', await pg2.inner_text('[data-pp-preview-text]'))
        await pg2.click('[data-pp-restore]'); await pg2.wait_for_load_state(); await pg2.wait_for_timeout(200)
        print('restored:', await pg2.inner_text('[data-progress-text="01"]'), '|', await pg2.inner_text('[data-pp-restore-status]'))
        await pg2.goto(B+'modules/01/wrap-up.html'); print('note back:', await pg2.input_value('#rq1'))
        await pg2.goto(B+'progress.html'); await pg2.screenshot(path='/tmp/gwt-shots-pp-mobile.png', full_page=True)
        print('errors', errs); await b.close()
asyncio.run(main())
