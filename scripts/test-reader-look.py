#!/usr/bin/env python3
"""Browser test of the reader look on a complete site folder: test-reader-look.py <site> [pictures folder]"""
import functools, http.server, os, sys, threading
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright
SITE, SHOTS = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=SITE)); threading.Thread(target=server.serve_forever, daemon=True).start()
U = f'http://127.0.0.1:{server.server_port}/library/'; PAGE = "#/read/Torat_Emet,_Parshas_Re'eh_1"; bad = []
def cloud(route):    # a reply in TorahCloud's form for one passage; "no comment" for the rest
    q = {k: v[0] for k, v in parse_qs(urlparse(route.request.url).query).items()}; hit = (q['book'], q['verse'], q['commentator']) == ('devarim', '26', 'rashbam')
    body = {'found': hit, 'error': None if hit else 'commentary_not_found', 'query': {'book': q['book'], 'chapter': int(q['chapter']), 'verse': int(q['verse']), 'commentator': q['commentator']}, 'comments': [{'index': 1, 'hebrew': 'היום מצות', 'english': 'today, commandments', 'license': {'english': 'CC BY-NC-SA 4.0'}}] if hit else []}
    route.fulfill(status=200 if hit else 404, json=body, headers={'Access-Control-Allow-Origin': '*'})
def ok(c, m):
    print('pass' if c else 'FAIL', m)
    if not c: bad.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(**({'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {}))
    for name, view, touch in (('desktop', (1440, 900), False), ('tablet', (820, 1180), True), ('phone', (390, 844), True), ('laptop', (1280, 640), False), ('tablet-side', (1180, 820), True), ('phone-side', (844, 390), True)):
        if os.environ.get('DEVICE') and name != os.environ['DEVICE']: continue
        c = b.new_context(viewport={'width': view[0], 'height': view[1]}, service_workers='block', has_touch=touch, is_mobile=touch); g = c.new_page(); g.route('https://torahcloud.org/**', cloud); errs = []
        g.on('pageerror', lambda e: errs.append(str(e)[:300]))
        shot = lambda n: SHOTS and g.screenshot(path=f'{SHOTS}/{n}-{name}.png')
        fits = lambda n: ok(g.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), f'{name}: {n} fits the screen')
        # the library panel: the sefarim have the panel's height, on every screen
        slides = "getComputedStyle(document.querySelector('.nl-side')).position==='fixed'"
        def openside():
            if g.evaluate(slides): g.locator('.nl-main .nl-btn').first.click(); g.wait_for_timeout(450)
        def whole(n): return g.evaluate("(()=>{const l=document.querySelector('.nl-list'),q=l.getBoundingClientRect();return [...l.querySelectorAll('a')].filter(a=>{const x=a.getBoundingClientRect();return x.top>=q.top-1&&x.bottom<=Math.min(q.bottom,innerHeight)+1}).length})()") >= n
        # the bar across the top, on the reader and the Weekly Torah pages: always in view, two lists, tap and keyboard
        for where in ('', 'blog/', 'blog/when-the-brothers-could-not-speak/', '#/audio', '#/read/Takanat_HaShavin_1'):
            g.goto('about:blank'); g.goto(U + where); g.wait_for_selector('.sb-group', state='attached', timeout=60000); g.wait_for_selector('#text .seg' if 'read' in where else 'h1,h2,.nl-hero', timeout=60000); g.wait_for_timeout(700)
            g.evaluate('scrollTo(0,1500)'); g.wait_for_timeout(300); fold = view[0] <= 860 or view[1] <= 560; title = name + ': bar on ' + (where or 'home')
            seen = "(s=>{const e=document.querySelector(s).getBoundingClientRect(),t=document.elementFromPoint(e.left+e.width/2,e.top+e.height/2);return e.top>=0&&e.bottom<=170&&!!t?.closest(s)})"
            ok(g.evaluate(seen + ("('.sb-menu')" if fold else "('.sb-top[data-n=books]')")), title + ' stays in view')
            if not fold and '.nl' in g.evaluate("document.documentElement.classList.contains('nl')?'.nl':''"): ok(g.evaluate("Math.abs(document.querySelector('header.top').getBoundingClientRect().top-42)<1.5"), title + ' sits above the reading toolbar')
            if not fold and 'read' in where: ok(g.evaluate("Math.abs(document.querySelector('.nl-tabs').getBoundingClientRect().top-document.querySelector('header.top').getBoundingClientRect().bottom)<2"), title + ': the layout tabs stay in view under the toolbar')
            def openbar():
                if fold and not g.locator('.sb-items.open').count(): g.locator('.sb-menu').click(); g.wait_for_timeout(150)
            for key, first, whole_list in (('weekly', 'blog/', 'blog/'), ('audio', '#/audio/shiur/', '#/audio')):
                openbar(); b_ = g.locator(f'.sb-top[data-n={key}]'); b_.click(); g.wait_for_selector(f'#sb-{key} a.new', timeout=30000); links = g.locator(f'#sb-{key} a')
                ok(b_.get_attribute('aria-expanded') == 'true' and first in links.first.get_attribute('href') and links.last.get_attribute('href').endswith(whole_list) and links.count() >= 6, f'{title}: {key} list, newest first, See all last')
                if not where: shot('bar-' + key)
                b_.focus(); g.keyboard.press('ArrowDown'); ok(g.evaluate("document.activeElement.classList.contains('new')"), f'{title}: {key} by keyboard')
                g.keyboard.press('Escape'); ok(g.locator(f'#sb-{key}').is_hidden() and g.evaluate("document.activeElement.dataset.n") == key, f'{title}: Escape closes {key}')
                if fold: g.keyboard.press('Escape')
            fits('bar on ' + (where or 'home'))
        g.goto('about:blank')
        g.goto(U); g.wait_for_selector('.nl-list.books a', state='attached', timeout=60000); g.wait_for_timeout(700); openside(); shot('side')
        share = g.locator('.nl-list').bounding_box()['height'] / view[1]; shelves = g.locator('#nlGroups button').count()
        ok(whole(5 if shelves < 3 else 3) and share >= (.58 if shelves < 3 else .48), f'{name}: the list of sefarim is large ({share:.2f} of the screen, {shelves} shelves)')
        for i in (1, 0): x = g.locator('#nlGroups button').nth(i); x.click(); ok(int(x.locator('small').inner_text()) == g.locator('.nl-list.books a').count() > 5, f'{name}: shelf {i + 1} and its count')
        g.evaluate("document.querySelector('.nl-list').scrollTop=1e6"); g.wait_for_timeout(150); ok(g.evaluate("(()=>{const l=document.querySelector('.nl-list').getBoundingClientRect(),a=[...document.querySelectorAll('.nl-list a')].pop().getBoundingClientRect();return a.bottom<=Math.min(l.bottom,innerHeight)+1})()"), f'{name}: the last sefer can be reached')
        g.locator('#nlTabMenu').click(); ok(g.locator('.nl-nav a').count() == 11 and g.locator('.nl-nav').is_visible() and not g.locator('.nl-list').is_visible(), f'{name}: the menu'); shot('side-menu'); g.locator('#nlTabBooks').click()
        g.locator('.nl-list.books a', has_text='Tzidkat HaTzadik').click(); g.wait_for_selector('.nl-list a[data-ref]', state='attached', timeout=60000); g.wait_for_timeout(500); openside(); g.locator('#nlFind').fill('100'); ok(0 < g.locator('.nl-list a:visible').count() < 5, f'{name}: finds a siman in the open sefer')
        g.locator('.nl-list a:visible').first.click(); g.wait_for_selector('#text .seg', timeout=60000); g.wait_for_timeout(1500); openside(); ok(g.evaluate("(()=>{const l=document.querySelector('.nl-list').getBoundingClientRect(),a=document.querySelector('.nl-list a.on')?.getBoundingClientRect();return !!a&&a.top>=l.top&&a.bottom<=l.bottom+1})()"), f'{name}: the open siman is marked and in view'); shot('side-in')
        ok(g.locator('.nl-list a.on .no').inner_text() == '100', f'{name}: the siman number shows')
        g.locator('#nlAll').click(); ok('Tzidkat' in g.locator('.nl-list.books a.on').inner_text() and g.locator('#q').is_visible(), f'{name}: back to all sefarim'); fits('panel')
        if g.evaluate(slides): g.locator('.nl-x').click(); g.wait_for_timeout(400); ok(g.locator('.nl-side').bounding_box()['x'] < 0, f'{name}: the panel closes')
        if name not in ('desktop', 'tablet', 'phone'): ok(not errs, f'{name}: no page errors {errs[:3]}'); c.close(); continue
        g.goto(U + PAGE); g.wait_for_selector('#text .seg', timeout=60000); g.wait_for_selector('.nl-rhead h1'); g.wait_for_timeout(2500); ok(g.locator('.nl-list a[data-ref] .no').count() == 0, f'{name}: no siman numbers beside a parsha')
        ok('Re' in g.locator('.nl-rhead h1').inner_text(), f'{name}: heading'); fits('reader'); shot('read')
        ok(g.evaluate("document.querySelector('#text').dataset.layout") == 'flow', f'{name}: opens in the paragraph interlinear')
        for v in ('inter', 'stack', 'side', 'flow'):
            g.locator(f'.nl-tabs [data-v="{v}"]').click(); g.wait_for_timeout(150); m = g.locator('#text .footnote-marker:visible').first; m.click(); g.wait_for_timeout(200)
            ok(g.evaluate("document.querySelector('#text').dataset.layout") == v and g.evaluate("!!document.querySelector('#noteDialog')?.open"), f'{name}: {v} layout and its note card'); v == 'flow' and shot('note'); g.keyboard.press('Escape')
        # the notes change with each edition: a link to this Rashbam is added to the first note when the page has none
        g.evaluate("document.querySelector('.reader-footnote a[href*=\"Rashbam_on_Deuteronomy.11.26\"]')||document.querySelector('#text .reader-footnote').insertAdjacentHTML('beforeend','<p><a href=\"https://www.sefaria.org/Rashbam_on_Deuteronomy.11.26\">Rashbam, Devarim 11:26</a></p>')")
        a = g.locator('.reader-footnote a[href*="Rashbam_on_Deuteronomy.11.26"]').first; a.evaluate("e=>{e.closest('.reader-footnote').classList.add('open');e.scrollIntoView({block:'center'});e.click()}"); g.wait_for_selector('#tcHost .tc-by', timeout=15000)
        ok('היום מצות' in g.locator('#tcHost').inner_text() and 'CC BY-NC-SA 4.0' in g.locator('#tcHost').inner_text() and g.locator('#tcHost .tc-by').get_attribute('href') == 'https://torahcloud.org/devarim/11#v26-rashbam', f'{name}: TorahCloud passage with credit, license and link'); shot('cloud'); g.locator('#pClose').click(); g.wait_for_timeout(300)
        for lang in ('he', 'en', 'bi'): g.locator(f'.nl-ctl [data-l="{lang}"]').click(); ok(g.evaluate("document.querySelector('#text').dataset.lang") == lang, f'{name}: language {lang}')
        where = g.evaluate('location.hash')
        if name == 'desktop': g.wait_for_selector('.nl-sidecol .maf-list a', timeout=30000); link = g.locator('.nl-sidecol .maf-list a').first
        else: g.locator('#text .mafteach-panel summary').first.click(); link = g.locator('#text .mafteach-panel .maf-list a:visible').first
        link.click(); g.wait_for_selector('#panel .qh', timeout=20000); g.wait_for_timeout(400); ok(g.evaluate('location.hash') == where, f'{name}: a parallel opens in the panel and the page stays'); shot('panel'); g.locator('#pClose').click()
        for theme in ('dark', 'light'): g.locator('#nlTheme').click(); ok(g.evaluate('document.documentElement.dataset.theme') == theme, f'{name}: {theme} theme'); theme == 'dark' and (g.evaluate('scrollTo(0,0)'), shot('dark'))
        # a device that remembers the old parchment opens in the day colors; the logo is an ayin
        g.evaluate("localStorage.setItem('rtl.theme','\"sepia\"')"); g.reload(); g.wait_for_selector('.nl-rhead h1', timeout=60000); g.wait_for_timeout(1500)
        ok(g.evaluate("[document.documentElement.dataset.theme,localStorage.getItem('rtl.theme'),getComputedStyle(document.body).backgroundColor].join()") == 'light,"light",rgb(247, 245, 239)', f'{name}: parchment gives way to day')
        ok(g.locator('.nl-mark').text_content() == 'ע', f'{name}: the logo is an ayin')
        g.locator('#nlStar').click(); g.evaluate('scrollTo(0,1600)'); g.wait_for_timeout(900); last = g.evaluate("JSON.parse(localStorage.getItem('rtl.history'))[0]"); ok(bool(last['seg']), f'{name}: the paragraph is remembered')
        g.goto(U); g.wait_for_selector('.nl-hero', timeout=60000); g.wait_for_timeout(800); fits('home'); shot('home'); ok(g.locator('.nl-hero').count() == 1 and last['t'] in g.locator('.nl-resume').inner_text(), f'{name}: home and continue card')
        ok(g.locator('#meshiv-new-edition').count() == 0 and g.locator('.weekly-picture img').count() == 4, f'{name}: weekly pictures are back, old notice gone')
        g.locator('.weekly-picture').first.scroll_into_view_if_needed(); g.wait_for_timeout(700); ok(g.evaluate("(()=>{const i=document.querySelector('.weekly-picture img');return i.complete&&i.naturalWidth>0&&i.getBoundingClientRect().height>100})()"), f'{name}: the first picture shows'); shot('blog')
        g.locator('.nl-resume a').click(); g.wait_for_selector('#text .seg'); g.wait_for_timeout(2500); ok(g.evaluate("s=>{const r=[...document.querySelectorAll('#text .seg')].find(x=>x.dataset.ref===s)?.getBoundingClientRect();return !!r&&r.top<innerHeight&&r.bottom>0}", last['seg']) and g.locator('#panel').is_hidden(), f'{name}: continues at the same paragraph')
        if touch: g.locator('.nl-main .nl-btn').first.click(); g.wait_for_timeout(450); ok(g.locator('.nl-side').bounding_box()['x'] >= 0, f'{name}: menu slides out'); shot('menu'); g.locator('#nlAll').click(); g.locator('#q').fill('Tzidkat HaTzadik 5'); g.wait_for_timeout(700); g.locator('#q').press('Enter'); g.wait_for_timeout(2000); ok('Tzidkat' in g.evaluate('decodeURIComponent(location.hash)') and g.locator('.nl-side').bounding_box()['x'] < 0, f'{name}: search goes there and the menu closes')
        for n, h, sel in (('bookmarks', '#/bookmarks', '.nl-hist a'), ('history', '#/history', '.nl-hist a'), ('mafteach', '#/mafteach?q=emunah', '#app'), ('audio', '#/audio', '#app'), ('downloads', '#/downloads', '.download-page'), ('support', '#/support', '#app'), ('contents', '#/book/Tzidkat_HaTzadik', '#toc a'), ('mei', '#/book/Mei_HaShiloach', '#toc a'), ('pri', '#/read/Peri_Tzadik,_Vayechi_1', '.seg'), ('tz', '#/read/Tzidkat_HaTzadik_100', '.seg'), ('sod', "#/read/Sod_Yesharim,_Re'eh", '.seg'), ('gemara', '#/read/Berakhot_2a', '#text')):
            g.goto(U + h); g.wait_for_selector(sel, timeout=60000); g.wait_for_timeout(1500); fits(n); shot('p-' + n)
        g.evaluate("document.getElementById('nlShare').click()"); g.wait_for_timeout(500); ok(g.evaluate("!!document.querySelector('dialog[open],[role=dialog]:not([hidden])')"), f'{name}: share opens'); shot('share')
        ok(not errs, f'{name}: no page errors {errs[:3]}'); c.close()
    b.close()
if bad: sys.exit('FAILED: ' + '; '.join(bad))
print('All checks passed.')
