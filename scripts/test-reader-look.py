#!/usr/bin/env python3
"""Browser test of the reader look on a complete site folder: test-reader-look.py <site> [pictures folder]"""
import functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright
SITE, SHOTS = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=SITE)); threading.Thread(target=server.serve_forever, daemon=True).start()
U = f'http://127.0.0.1:{server.server_port}/library/'; PAGE = "#/read/Torat_Emet,_Parshas_Re'eh_1"; bad = []
def ok(c, m):
    print('pass' if c else 'FAIL', m)
    if not c: bad.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(**({'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {}))
    for name, view, touch in (('desktop', (1440, 900), False), ('tablet', (820, 1180), True), ('phone', (390, 844), True)):
        c = b.new_context(viewport={'width': view[0], 'height': view[1]}, service_workers='block', has_touch=touch, is_mobile=touch); g = c.new_page(); errs = []
        g.on('pageerror', lambda e: errs.append(str(e)[:300]))
        shot = lambda n: SHOTS and g.screenshot(path=f'{SHOTS}/{n}-{name}.png')
        fits = lambda n: ok(g.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), f'{name}: {n} fits the screen')
        g.goto(U + PAGE); g.wait_for_selector('#text .seg', timeout=60000); g.wait_for_selector('.nl-rhead h1'); g.wait_for_timeout(2500)
        ok('Re' in g.locator('.nl-rhead h1').inner_text(), f'{name}: heading'); fits('reader'); shot('read')
        ok(g.evaluate("document.querySelector('#text').dataset.layout") == 'flow', f'{name}: opens in the paragraph interlinear')
        for v in ('inter', 'stack', 'side', 'flow'):
            g.locator(f'.nl-tabs [data-v="{v}"]').click(); g.wait_for_timeout(150); m = g.locator('#text .footnote-marker:visible').first; m.click(); g.wait_for_timeout(200)
            ok(g.evaluate("document.querySelector('#text').dataset.layout") == v and g.evaluate("!!document.querySelector('#noteDialog')?.open"), f'{name}: {v} layout and its note card'); v == 'flow' and shot('note'); g.keyboard.press('Escape')
        for lang in ('he', 'en', 'bi'): g.locator(f'.nl-ctl [data-l="{lang}"]').click(); ok(g.evaluate("document.querySelector('#text').dataset.lang") == lang, f'{name}: language {lang}')
        where = g.evaluate('location.hash')
        if name == 'desktop': g.wait_for_selector('.nl-sidecol .maf-list a', timeout=30000); link = g.locator('.nl-sidecol .maf-list a').first
        else: g.locator('#text .mafteach-panel summary').first.click(); link = g.locator('#text .mafteach-panel .maf-list a:visible').first
        link.click(); g.wait_for_selector('#panel .qh', timeout=20000); g.wait_for_timeout(400); ok(g.evaluate('location.hash') == where, f'{name}: a parallel opens in the panel and the page stays'); shot('panel'); g.locator('#pClose').click()
        for theme in ('dark', 'sepia', 'light'): g.locator('#nlTheme').click(); ok(g.evaluate('document.documentElement.dataset.theme') == theme, f'{name}: {theme} theme'); theme == 'dark' and (g.evaluate('scrollTo(0,0)'), shot('dark'))
        g.locator('#nlStar').click(); g.evaluate('scrollTo(0,1600)'); g.wait_for_timeout(900); last = g.evaluate("JSON.parse(localStorage.getItem('rtl.history'))[0]"); ok(bool(last['seg']), f'{name}: the paragraph is remembered')
        g.goto(U); g.wait_for_selector('.nl-hero', timeout=60000); g.wait_for_timeout(800); fits('home'); shot('home'); ok(g.locator('.nl-hero').count() == 1 and last['t'] in g.locator('.nl-resume').inner_text(), f'{name}: home and continue card')
        ok(g.locator('#meshiv-new-edition').count() == 0 and g.locator('.weekly-picture img').count() == 4, f'{name}: weekly pictures are back, old notice gone')
        g.locator('.weekly-picture').first.scroll_into_view_if_needed(); g.wait_for_timeout(700); ok(g.evaluate("(()=>{const i=document.querySelector('.weekly-picture img');return i.complete&&i.naturalWidth>0&&i.getBoundingClientRect().height>100})()"), f'{name}: the first picture shows'); shot('blog')
        g.locator('.nl-resume a').click(); g.wait_for_selector('#text .seg'); g.wait_for_timeout(2500); ok(g.evaluate("s=>{const r=[...document.querySelectorAll('#text .seg')].find(x=>x.dataset.ref===s)?.getBoundingClientRect();return !!r&&r.top<innerHeight&&r.bottom>0}", last['seg']) and g.locator('#panel').is_hidden(), f'{name}: continues at the same paragraph')
        if touch: g.locator('.nl-main .nl-btn').first.click(); g.wait_for_timeout(450); ok(g.locator('.nl-side').bounding_box()['x'] >= 0, f'{name}: menu slides out'); shot('menu'); g.locator('#q').fill('Tzidkat HaTzadik 5'); g.wait_for_timeout(700); g.locator('#q').press('Enter'); g.wait_for_timeout(2000); ok('Tzidkat' in g.evaluate('decodeURIComponent(location.hash)') and g.locator('.nl-side').bounding_box()['x'] < 0, f'{name}: search goes there and the menu closes')
        for n, h, sel in (('bookmarks', '#/bookmarks', '.nl-hist a'), ('history', '#/history', '.nl-hist a'), ('mafteach', '#/mafteach?q=emunah', '#app'), ('audio', '#/audio', '#app'), ('downloads', '#/downloads', '.download-page'), ('support', '#/support', '#app'), ('contents', '#/book/Tzidkat_HaTzadik', '#toc a'), ('mei', '#/book/Mei_HaShiloach', '#toc a'), ('pri', '#/read/Peri_Tzadik,_Vayechi_1', '.seg'), ('tz', '#/read/Tzidkat_HaTzadik_100', '.seg'), ('sod', "#/read/Sod_Yesharim,_Re'eh", '.seg'), ('gemara', '#/read/Berakhot_2a', '#text')):
            g.goto(U + h); g.wait_for_selector(sel, timeout=60000); g.wait_for_timeout(1500); fits(n); shot('p-' + n)
        g.evaluate("document.getElementById('nlShare').click()"); g.wait_for_timeout(500); ok(g.evaluate("!!document.querySelector('dialog[open],[role=dialog]:not([hidden])')"), f'{name}: share opens'); shot('share')
        ok(not errs, f'{name}: no page errors {errs[:3]}'); c.close()
    b.close()
if bad: sys.exit('FAILED: ' + '; '.join(bad))
print('All checks passed.')
