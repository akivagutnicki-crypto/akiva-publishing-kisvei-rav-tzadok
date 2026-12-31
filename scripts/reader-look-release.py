#!/usr/bin/env python3
"""Reader look of December 2026: the Shas & Halachah Library's layout, colors and slide-out source panel, with reading
history, bookmarks and the last place (dist/library/reader-look.js and .css). Also: the weekly essays from Vayeishev on
have their picture on the home page again, and the "New interlinear edition: Meshiv HaTa'anah" notice is retired.
Applied to the current complete Pages artifact, like the weekly releases.
Modes: metadata | restore <tar> | apply | verify | guard | published"""
import importlib.util, json, re, shutil, sys, time
from html import escape
from pathlib import Path

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec); spec.loader.exec_module(release)
base = release.base
NAME = 'reader-look'
release.ROOT = Path('.' + NAME + '-site')
release.META, release.STATE, release.REPORT = (Path(f'{NAME}-{x}.json') for x in ('publication', 'baseline', 'verification'))
MARK = NAME + '-20261230a'
CARDS = {   # section class: (folder, picture description, which part stays in view when the picture is cropped)
    'vayigash': ('when-the-brothers-could-not-speak', 'Yosef reveals his identity to his eleven brothers in Egypt', '12%'),
    'mikeitz': ('the-rebbe-saw-something-i-couldnt', 'Motzei Shabbos, late at night: the line for a bracha and a word of advice', '52%'),
    'chanukah': ('two-mountains-one-light', 'Moshe at Har Sinai and Eliyahu at Har HaCarmel, lit by one light', '82%'),
    'vayeishev': ('the-fly-the-frogs-and-the-flame', 'A single oil flame beside an open sefer', '74%'),
}
FILES = [f'library/blog/{slug}/home-card.jpg' for slug, *_ in CARDS.values()]
CSS = 'library/reader-look.css'
ICONS = ['library/icons/' + x for x in ('icon.svg', 'icon-192.png', 'icon-512.png', 'maskable-512.png', 'apple-touch-icon.png', 'favicon-32.png')]    # the logo, with an ayin
BAR = ['library/site-bar.css', 'library/site-bar.js']     # the bar across the top: Library, Our Books, Weekly Torah, Audio
ASSETS = [CSS, *BAR, 'library/manifest.webmanifest', *ICONS]
START, END = '/* reader-look:start */', '/* reader-look:end */'
TC, TC_END = '/* torahcloud-panel:start */', '/* torahcloud-panel:end */'
SE, SE_END = '/* shas-editions:start */', '/* shas-editions:end */'     # the Shas & Halachah Library's own interlinear editions in the source panel     # TorahCloud's translations in the source panel (their pilot API)
FONTS = '<link id="reader-look-fonts" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600&family=DM+Sans:wght@400;500;600&family=Frank+Ruhl+Libre:wght@400;500;700&family=Source+Serif+4:ital,wght@0,400;0,600;0,700;1,400&display=swap" rel="stylesheet">'
blog_pages = lambda: sorted(str(p.relative_to(release.ROOT)) for p in (release.ROOT / 'library/blog').rglob('index.html') if p.parent.name != 'read-pdf')    # a PDF fills those pages
release.allowed = lambda: {'library/index.html', 'library/sw.js'} | set(ASSETS) | set(FILES) | set(blog_pages())
# The picture sits beside the text as on the earlier weekly cards, and above it on a phone.
STYLE = '''<style id="home-weekly-pictures-style">
section[class^="weekly-"].has-picture{display:grid;grid-template-columns:210px minmax(0,1fr);column-gap:21px;padding:0;overflow:hidden}
section[class^="weekly-"].has-picture>.weekly-picture{grid-column:1;grid-row:1/span 5;display:block;min-height:176px;position:relative}
section[class^="weekly-"].has-picture>.weekly-picture img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
section[class^="weekly-"].has-picture>:not(.weekly-picture){grid-column:2;margin-right:20px}
section[class^="weekly-"].has-picture>.eyebrow{margin-top:20px}
section[class^="weekly-"].has-picture>:last-child{margin-bottom:20px}
@media(max-width:680px){section[class^="weekly-"].has-picture{grid-template-columns:minmax(0,1fr)}section[class^="weekly-"].has-picture>.weekly-picture{grid-row:auto;height:180px}section[class^="weekly-"].has-picture>:not(.weekly-picture){grid-column:1;margin-left:18px;margin-right:18px}}
</style>'''


def add_bar(s, up, reader):
    """The bar right after <body>, as plain links; site-bar.js makes the lists. up: from this page to library/."""
    s = re.sub(r'<!-- site-bar:start -->.*?<!-- site-bar:end -->\n?', '', s, flags=re.S); s = re.sub(r'<(?:link|script)[^>]*(?:site-bar\.(?:css|js)|site-bar-font)[^>]*>(?:</script>)?\n?', '', s)
    home = '#/' if reader else (up or './'); books = '../' + up; audio = ('' if reader else up) + '#/audio'
    bar = ('<!-- site-bar:start --><nav class="sb" id="siteBar" aria-label="Akiva Publishing">' + f'<a class="sb-brand" href="{home}"><i aria-hidden="true">ע</i>Akiva Publishing</a>'
           + f'<div class="sb-items" id="sbItems"><a class="sb-top" data-n="library" href="{home}">Library</a><a class="sb-top" data-n="books" href="{books}">Our Books</a><a class="sb-top" data-n="weekly" href="{up}blog/">Weekly Torah</a><a class="sb-top" data-n="audio" href="{audio}">Audio</a></div>'
           + '<button class="sb-menu" type="button" aria-expanded="false" aria-controls="sbItems">Explore</button></nav><!-- site-bar:end -->\n')
    tags = ('' if reader else FONTS.replace('id="reader-look-fonts"', 'id="site-bar-font"') + '\n') + f'<link rel="stylesheet" href="{up}site-bar.css?v={MARK}">\n<script defer src="{up}site-bar.js?v={MARK}"></script>\n'
    assert s.count('</head>') == 1, 'Unknown page frame'; i = s.index('</head>'); s = s[:i] + tags + s[i:]
    m = re.compile(r'<body[^>]*>\n?').search(s, s.index('</head>')); assert m and m.start() - s.index('</head>') < 20, 'Unknown page frame'    # the page's own <body>, not one inside a script
    return s[:m.end()] + ('' if m[0].endswith('\n') else '\n') + bar + s[m.end():]


def patch(lib):
    page = lib / 'index.html'; s = page.read_text()
    for key, (slug, alt, pos) in CARDS.items():
        src = f'blog/{slug}/home-card.jpg'
        if src in s: continue
        head = re.compile(r'<section class="weekly-%s-feature"([^>]*)>' % key)
        assert len(head.findall(s)) == 1, 'Unknown weekly card: ' + key
        s = head.sub(lambda m: f'<section class="weekly-{key}-feature has-picture"{m[1]}><a class="weekly-picture" href="blog/{slug}/" tabindex="-1" aria-hidden="true"><img src="{src}" alt="{escape(alt)}" style="object-position:{pos} 50%" loading="lazy" decoding="async"></a>', s)
    if 'id="home-weekly-pictures-style"' not in s:
        assert s.count('</head>') == 1; s = s.replace('</head>', STYLE + '\n</head>', 1)
    s, n = re.subn(r'''\$\{localBook\("Meshiv HaTa'anah"\) \? `<div class="study-entry" id="meshiv-new-edition">.*?</div>` : ''\}\s*''', '', s, flags=re.S)
    assert n == 1 or 'id="meshiv-new-edition"' not in s, 'Unknown Meshiv notice'
    # the look: a stylesheet, and a script that runs last inside the reader's own script (like panel-preview.js)
    code = START + '\n' + Path('dist/library/reader-look.js').read_text().strip() + '\n' + END + '\n'
    if START in s: s = s[:s.index(START)] + code + s[s.index(END) + len(END) + 1:]
    else:
        i = s.index('/* The Android wrapper intentionally blocks third-party cookies.'); j = s.index('\n})();\n</script>', i); s = s[:j + 1] + code + s[j + 1:]
    if TC in s: s = s[:s.index(TC)] + s[s.index(TC_END) + len(TC_END) + 1:]
    k = s.index(END) + len(END) + 1; s = s[:k] + TC + '\n' + Path('dist/library/torahcloud-panel.js').read_text().strip() + '\n' + TC_END + '\n' + s[k:]
    if SE in s: s = s[:s.index(SE)] + s[s.index(SE_END) + len(SE_END) + 1:]
    k = s.index(TC_END) + len(TC_END) + 1; s = s[:k] + SE + '\n' + Path('dist/library/shas-editions.js').read_text().strip() + '\n' + SE_END + '\n' + s[k:]
    link = f'{FONTS}\n<link id="reader-look-css" rel="stylesheet" href="reader-look.css?v={MARK}">'
    s = re.sub(r'<link id="reader-look-(?:fonts|css)"[^>]*>\n?', '', s); assert s.count('</head>') == 1; s = s.replace('</head>', link + '\n</head>', 1)
    assert s.count(START) == s.count(END) == s.count('id="reader-look-css"') == s.count(TC) == s.count(TC_END) == s.count(SE) == s.count(SE_END) == 1
    # the logo (a new address, so a browser that kept the old picture asks again) and the window color of the Shas & Halachah Library
    s = re.sub(r'(<link rel="(?:icon|apple-touch-icon)" href="icons/[\w-]+\.(?:png|svg))(?:\?[^"]*)?"', r'\1?v=ayin"', s)
    s, n = re.subn(r'(<meta name="theme-color" content=)"#[0-9a-fA-F]+"', r'\1"#1d3a32"', s); assert n == 1
    page.write_text(add_bar(s, '', True))
    for p in (lib / 'blog').rglob('index.html'):
        if p.parent.name != 'read-pdf': p.write_text(add_bar(p.read_text(), '../' * (len(p.relative_to(lib).parts) - 1), False))
    sw = lib / 'sw.js'; s = sw.read_text()
    if MARK not in s:
        s = re.sub(NAME + r'-\d{8}[a-z]?-', '', s); s = re.sub(r'\n  "\./reader-look\.css\?v=[^\n]*', '', s)    # an earlier edition of the look
        assert s.count('const SHELL = `') == 1; s = s.replace('const SHELL = `', 'const SHELL = `' + MARK + '-', 1)
        head = 'const SHELL_FILES = ['; assert s.count(head) == 1
        s = s.replace(head, head + '\n  ' + ', '.join(json.dumps(x) for x in ['./reader-look.css?v=' + MARK] + ['./' + f[8:] + '?v=' + MARK for f in BAR] + ['./' + f[8:] for f in FILES]) + ',', 1)
    sw.write_text(s)


def apply():
    for f in FILES: shutil.copyfile(Path('dist') / f, release.ROOT / f)
    for f in ASSETS: shutil.copyfile(Path('dist') / f, release.ROOT / f)
    patch(release.ROOT / 'library'); print('Reader look and weekly pictures applied.')


def verify():
    before = json.loads(release.STATE.read_text())['files']; after = base.inventory(release.ROOT)
    changed = {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}
    assert not before.keys() - after.keys() and changed <= release.allowed(), 'Unrelated files changed: ' + str(sorted(changed - release.allowed())[:10])
    s = (release.ROOT / 'library/index.html').read_text()
    assert s.count('class="weekly-picture"') >= len(CARDS) and 'meshiv-new-edition' not in s and s.count(START) == 1 and (release.ROOT / CSS).is_file()
    for p in ['library/index.html', *blog_pages()]: t = (release.ROOT / p).read_text(); assert t.count('id="siteBar"') == t.count('site-bar.js?v=' + MARK) == t.count('site-bar.css?v=' + MARK) == 1, 'Bar: ' + p
    sw = (release.ROOT / 'library/sw.js').read_text(); assert sw.count('./reader-look.css?v=') == 1 and sw.count(NAME + '-2026') == 4 and all(sw.count('./' + f[8:]) == 1 for f in BAR) and all(sw.count('./' + f[8:]) == 1 for f in FILES), 'Offline list'
    base.write_json(release.REPORT, {'expected': {k: after[k] for k in sorted(changed)}}); print(f'{len(changed)} files changed; all others kept.')


def published():
    for path, digest in json.loads(release.REPORT.read_text())['expected'].items():
        for attempt in range(12):
            try: assert base.live_digest(path) == digest, path; break
            except (OSError, AssertionError):
                if attempt == 11: raise
                time.sleep(8)
    print('Public files match.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    elif mode == 'source': patch(Path(sys.argv[2]))
    else: {'metadata': release.metadata, 'apply': apply, 'verify': verify, 'guard': release.guard, 'published': published}[mode]()
