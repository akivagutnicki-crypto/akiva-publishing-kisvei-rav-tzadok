import re, sys
sys.path.insert(0, '/tmp/claude-0/links')
import scan, live, mapper as M
from urllib.parse import quote
def decide(ref, st):
    """-> (final_ref, kind) or (None, reason)"""
    if st in ('ok', 'ok-parsha', 'ok-section', 'ok-context', 'kisvei', 'manual'): return ref, st
    if st == 'live':
        # Rav Tzadok continuation refs ('… 68 and 229') are checked against the exported text
        t, a, b = live.ends(ref)
        if t in M.RTX:
            return (ref, 'ok') if M.rt_ok(t, [], a) and (b is None or M.rt_ok(t, [], b)) else (None, 'bad-address')
        if live.verdict(ref): return ref, 'api'
        if t == 'Resisei Layla' and a and int(a[0]) <= len(live.RL): return 'Resisei Layla ' + a[0], 'ok-section'
        return None, 'api-rejected'
    return None, st
def url(ref):
    if ref.startswith('KV:'):
        r = ref[3:]
        return 'https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/library/#/read/' + quote(r, safe='').replace('%20', '_').replace('%2C', ',').replace('%3A', ':')
    SPECIAL = {'Sifra, Bechukotai, Chapter 4': 'Sifra,_Bechukotai,_Chapter_4', 'Sifra, Bechukotai, Section 1:3': 'Sifra,_Bechukotai,_Section_1.3',
               'Guide for the Perplexed, Part 2, Introduction': 'Guide_for_the_Perplexed,_Part_2,_Introduction', "Be'er HaGolah, Well 7 6": "Be'er_HaGolah,_Well_7.6"}
    if ref in SPECIAL: return 'https://www.sefaria.org/' + quote(SPECIAL[ref], safe="_,.:-")
    m = re.match(r"^(.*?) (\d[\dab:.\-–]*)$", ref)
    path = (m[1].replace(' ', '_') + '.' + m[2].replace(':', '.')) if m else ref.replace(' ', '_')
    return 'https://www.sefaria.org/' + quote(path, safe="_,.:-")
def links(text):
    out = []
    for s, e, ref, st in scan.find_all(text):
        if ref is None: out.append((s, e, None, st)); continue
        r, k = decide(ref, st)
        out.append((s, e, r, k))
    return out
