import re, sys
sys.path.insert(0,'/tmp/claude-0/links')
import mapper as M
WORD = r"(?:[A-Z][\w'’\-]*\.?|[IVX]+|on|of|the|and|de|bar|ben|la|shel|in|vol\.|part|festival|discourses|Chiddushei|Rabbeinu)"
ADDR = r"\d+[ab]?(?::\d+[ab]?)*(?:\s?[–\-]\s?\d+[ab]?(?::\d+[ab]?)*)?"
SPAN = re.compile(r"(?P<t>" + WORD + r"(?:(?:,\s|\s)" + WORD + r")*)[ ,]+(?:ch\.\s|chapter\s|Shoresh\s)?(?P<a>" + ADDR + r")(?![\d])")
def find_refs(text):
    """Yield (start, end, ref, status) for each ref found; the span covers the resolved title words + address."""
    out = []; prev = None
    for m in SPAN.finditer(text):
        t, a = m['t'], m['a']
        # 'ch. 7' style
        words = list(re.finditer(r"[^\s,]+", t))
        res = None
        for k in range(len(words)):
            sub = t[words[k].start():]
            sub2 = re.sub(r",?\s*ch\.$", "", sub)
            r = M.resolve(sub2.strip(' ,'), a, text[m.end():m.end()+60])
            if r[0]:
                res = (m.start('t') + words[k].start(), m.end('a'), r[0], r[1])
                ttl = re.sub(r' [\d:ab\-]+$', '', r[0])
                prev = (ttl, M.norm(sub2).split(',')[0], None, None); break
            if k == 0: first_reason = r[1]
        if not res:
            pm = re.search(r"(Sod Yesharim|Beis Yaakov(?:, (?:Shemos|Vayikra|Bamidbar|Devarim|Moadim))?|Pri Tzaddik|Tiferes Yosef|Mei HaShiloach(?: II| I)?|Toras Emes|Imrei Emes|Ne'os Deshe|Likkutei Maamarim|Likutei Ma'amarim|Dover Tzedek|Ohr Zarua LaTzaddik|Sichas Malachei HaShareis|Sichas Malachei HaShares|Maharal|Yerushalmi|Jerusalem Talmud),?\s*\(\s*$", M.norm(text[max(0,m.start('t')-40):m.start('t')]))
            if pm:
                r = M.resolve(pm[1] + ', ' + M.norm(t), a, '')
                if r[0]: res = (m.start('t'), m.end('a'), r[0], r[1])
        if not res and prev:
            mm = re.match(r"(?:and|&)\s*(.*)$", M.norm(t))
            if mm:
                rest = mm[1]
                cands = [prev[0]] if not rest else [prev[1] + ', ' + rest, rest]
                for c in cands:
                    r = M.resolve(c, a, '') if rest else (None, '')
                    if not rest:
                        X, Y = M.splitaddr(a); st = M.check(prev[0], X, Y) if prev[2] is None else M.check(None, X, Y, nodes=prev[3], rt=prev[2])
                        r = (M.mkref(prev[0], X, Y), st) if st in ('ok', 'live') else (None, '')
                    if r[0]:
                        res = (m.start('t') + t.index(mm[1]) if rest else m.start('a'), m.end('a'), r[0], r[1]); break
        if res: out.append(res)
        else: out.append((m.start(), m.end(), None, first_reason + ' || ' + m.group(0)))
    return out

CTX = re.compile(r"\b(Rashi|Tosafos|Tosafot|Maharsha|Ran|Rashba|Ritva|Rabbeinu Yonah|Bartenura)\b(?=\s*(?:there\b|ad loc\b|\(s\.v\.|:|,\s*s\.v\.))")
def find_all(text):
    refs = find_refs(text)
    bases = [(s, e, r) for s, e, r, st in refs if r and re.fullmatch(r"(?:%s) \d+[ab]" % '|'.join(map(re.escape, set(M.MAS.values()))), r)]
    tan = [(s, e, r) for s, e, r, st in refs if r and re.fullmatch(r"(?:%s) \d+:\d+" % '|'.join(map(re.escape, set(M.TANACH.values()))), r)]
    taken = [(s, e) for s, e, r, st in refs if r]
    extra = []
    for m in CTX.finditer(text):
        if any(s <= m.start() < e for s, e in taken): continue
        c = m[1]
        prior = [b for b in bases if b[1] <= m.start()]
        priort = [b for b in tan if b[1] <= m.start()]
        if prior and len({b[2] for b in prior}) == 1 and c in M.COMM:
            base = prior[-1][2]; t, d = base.rsplit(' ', 1)
            title = M.COMM[c] + ' ' + t
            if M.addr_ok(title, [d]): extra.append((m.start(), m.end(), title + ' ' + d, 'ok-context'))
        elif priort and not prior and len({b[2] for b in priort}) == 1 and c in ('Rashi',) and text[m.end():m.end()+7].strip().startswith('there'):
            base = priort[-1][2]; t, d = base.rsplit(' ', 1)
            title = 'Rashi on ' + t
            if M.addr_ok(title, d.split(':')): extra.append((m.start(), m.end(), title + ' ' + d, 'ok-context'))
    return sorted(refs + extra)
