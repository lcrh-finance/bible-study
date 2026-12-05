"""Smoke-test the app at a given date, phone and desktop widths.

Usage: python3 check_app.py DIR YYYY-MM-DD [DIR ...]
Serves DIR, fakes today's date, opens the Summaries and Sabbath School tabs, and prints
what each shows plus any JavaScript errors. Exit code 1 if there are errors.
Needs: pip install playwright (Chrome at /usr/bin/google-chrome, or set CHROME).
"""
import asyncio, subprocess, sys, time, os, datetime
from playwright.async_api import async_playwright

CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
date = sys.argv[2]
dirs = [sys.argv[1]] + sys.argv[3:]
fail = False


async def run(d, port, w):
    global fail
    srv = subprocess.Popen(['python3', '-m', 'http.server', str(port), '-d', d], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': w, 'height': 860}); errs = []
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.clock.install(time=datetime.datetime.fromisoformat(date + 'T09:00:00'))
            U = f'http://localhost:{port}/index.html'
            await pg.goto(U + '#sum'); await pg.wait_for_selector('#sum-body .sumc', timeout=20000); await pg.wait_for_timeout(800)
            print(f'{d} @{w}px {date}')
            for k in range(3):
                print('   ', await pg.text_content('#sum-sub'), '|', [x[:50] for x in await pg.locator('#sum-body h3').all_text_contents()],
                      '| days', await pg.locator('.sumd li').count(), '| texts', await pg.locator('#sum-body .rf').count())
                await pg.click('#sum-next'); await pg.wait_for_timeout(200)
            await pg.evaluate("location.hash='ss'"); await pg.wait_for_timeout(800)
            print('    SS:', await pg.text_content('#ss-title'), '| answer buttons', await pg.locator('[data-ans]').count(),
                  '|', (await pg.locator('#ss-mission').inner_text())[:90].replace('\n', ' '))
            print('    errors:', errs or 'none'); fail = fail or bool(errs)
            await b.close()
    finally:
        srv.kill()


async def main():
    port = 8890
    for d in dirs:
        for w in (390, 1366):
            await run(d, port, w); port += 1

asyncio.run(main())
sys.exit(1 if fail else 0)
