import os, sys, shutil, subprocess, base64, time, threading, http.server, functools
S = sys.argv[1]
sys.path.insert(0, 'scripts'); import reader_flow
f = os.path.join(S, 'library/index.html'); t = reader_flow.patch(open(f).read()); open(f, 'w').write(t); print('patched live page')
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'playwright'], check=True)
subprocess.run([sys.executable, '-m', 'playwright', 'install', '--with-deps', 'chromium'], check=True, stdout=subprocess.DEVNULL)
import site, importlib; site.addsitedir(site.getusersitepackages()); importlib.invalidate_caches()
from playwright.sync_api import sync_playwright
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=S)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8765), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.makedirs('/tmp/shots', exist_ok=True)
def out(name, png):
    open(f'/tmp/shots/{name}.jpg', 'wb').write(png); print('SHOT', name, len(png))
with sync_playwright() as p:
    b = p.chromium.launch()
    VIEWS = [('phone', 390, 844), ('phone-land', 844, 390), ('tablet', 820, 1180), ('tablet-land', 1180, 820), ('laptop', 1366, 768), ('desktop', 1920, 1080)]
    CASES = [(v + '-' + bk, ref, w, h) for v, w, h in VIEWS for bk, ref in [('tz', 'Tzidkat_HaTzadik_2'), ('pt', 'Peri_Tzadik,_Vayechi_1')] if bk == 'tz' or v in ('phone', 'tablet', 'desktop')]
    for name, ref, w, h in CASES:
        pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
        print(name, 'overflow-x', end=' ')
        pg.add_init_script("localStorage.setItem('rtl.lang','\"bi\"');localStorage.setItem('rtl.layout','\"flow\"')")
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(f'http://127.0.0.1:8765/library/#/read/{ref}'); pg.wait_for_timeout(6000)
        print(name, 'errors', errs[:3], 'il sections', pg.locator('.sec.il').count())
        if pg.locator('.seg-il').count(): pg.locator('.seg-il').first.scroll_into_view_if_needed(); pg.wait_for_timeout(500)
        print(pg.evaluate('document.documentElement.scrollWidth > window.innerWidth'))
        out(name, pg.screenshot(type='jpeg', quality=55))
        m = pg.locator('.seg-il .footnote-marker').first
        print(name, 'marker count', m.count())
        if m.count():
            print(name, 'markers', pg.locator('.seg-il .footnote-marker').count(), 'visible', m.is_visible())
            m.click(); pg.wait_for_timeout(800)
            print(name, 'dialog open', pg.locator('#noteDialog[open]').count())
            out(name + '-note', pg.screenshot(type='jpeg', quality=55))
    b.close()
