# Section lengths from Sefaria's /api/shape (fetched 2026-12-13), used to check every linked address.
# int = number of segments in a depth-1 text; list = segments per chapter; nested list = depth 3.
SH = {
'Bereshit Rabbah': [15,5,9,7,10,9,5,13,14,9,10,16,17,10,7,6,8,6,12,12,9,13,7,7,3,7,4,9,5,10,14,11,7,15,3,8,8,14,16,6,10,8,9,23,10,13,10,21,14,12,11,13,15,6,8,11,4,9,12,16,7,4,14,10,23,7,13,14,8,20,10,6,12,17,13,9,3,16,8,12,5,15,5,22,14,6,10,7,9,6,11,9,12,9,4,5,6,20,12,13],
'Shemot Rabbah': [36,6,17,4,23,5,5,3,13,7,6,7,7,4,31,4,5,12,8,19,11,3,15,4,12,3,9,6,9,24,17,9,8,3,6,4,4,9,1,4,7,9,9,10,6,5,9,6,2,5,8,5],
'Vayikra Rabbah': [15,12,7,8,8,6,6,4,9,9,9,5,5,9,9,9,7,5,6,12,12,10,13,9,8,9,12,6,12,16,11,8,6,16,12,6,4],
'Bamidbar Rabbah': [12,26,14,20,9,11,10,9,49,25,8,21,20,22,25,28,6,23,33,25,25,9,14],
'Devarim Rabbah': [25,38,17,11,15,14,12,7,9,4,10],
'Shir HaShirim Rabbah': [[11,8,3,11,4,5,2,1,6,3,1,3,1,3,4,3,2,0,0,0],[3,6,5,1,3,1,1,2,5,0,1,1,4,8,3,2,1],[2,1,1,2,0,7,5,0,1,4,2],[3,0,1,8,2,2,1,3,1,1,2,5,0,1,1,1],[3,2,1,0,1,1,1,1,1,0,6,2,1,3,2,6],[1,6,0,2,1,1,1,1,5,1,1,1],[2,3,3,0,3,1,1,1,1,1,1,1,1,1],[1,1,0,0,1,4,1,2,3,2,1,2,1]],
'Esther Rabbah, Petichta': 12,
'Esther Rabbah': [20,14,15,12,4,14,25,7,4,15],
'Kohelet Rabbah': [[2,1,1,5,2,1,9,6,1,1,1,1,1,1,2,1,0,1],[1,4,1,1,1,1,1,2,1,1,1,0,1,1,5,1,1,0,0,1,1,0,1,1,1,1],[1,3,1,1,1,1,1,2,1,1,3,1,0,1,1,1,1,1,1,1,1,1],[1,1,1,0,1,1,1,1,1,0,0,0,1,1,1,1,1],[0,1,0,1,1,1,1,5,0,2,5,1,1,1,1,1,1,1,1],[1,1,1,1,1,1,0,1,1,1,1,1],[4,5,1,1,1,1,2,1,1,0,1,0,1,3,1,1,1,1,4,1,0,0,4,0,0,3,1,1,1],[5,1,1,1,1,1,0,1,1,1,1,0,1,0,1,1,1],[2,0,0,1,1,1,1,1,1,3,2,1,1,1,8,1,1,3],[2,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0,1,1,1],[1,1,1,0,1,1,1,1,1],[1,1,1,1,1,1,1,0,1,1,1,1,1,1]],
'Eikhah Rabbah, Petichta': 34,
'Eikhah Rabbah': [57,25,23,25,22],
'Ruth Rabbah': [5,24,7,9,15,4,16,1],
'Tzidkat HaTzadik': [3]+[1]*262+[4],
'Machshavot Charutz': [7,1,4,6,4,3,19,18,17,3,8,9,8,7,17,5,18,9,22,15,6],
'Dover Tzedek, Miscellany': [12,7,13,156],
'Dover Tzedek, Kuntres Ner HaMitzvot': [7,53],
'Dover Tzedek, Kuntres Dover Tzedek, Eruvin': [8,10,7,5],
'Dover Tzedek, Kuntres Dover Tzedek, Berakhot': [7,2,30],
'Divrei Soferim': [2,1,1,1,1,1,1,1,1,2,2,1,2,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,2,1,1,2,4,1,2,5,1,12],
'Takanat HaShavin': [1,1,1,1,1,1,4,1,1,1,1,1,1,1,1],
'Yisrael Kedoshim': [5,5,3,2,39,33,36,22,16,28],
'Likkutei Maamarim, On Book of Joshua': 28,
'Likkutei Maamarim, Compositions on the Festivals': [1,1,1,2,3,1,1,6,4,10,13,3,5,4,4,44],
'Likkutei Maamarim, On Shimshon': 23,
'Midrash Tehillim': [20,14,9,16,11,8,20,6,21,11,7,4,7,8,4,11,15,33,17,6,5,27,6,8,15,8,8,6,1,6,6,2,1,2,2,5,3,1,3,4,4,5,0,2,7,2,2,7,2,2,3,6,4,3,3,2,2,1,4,3,3,4,3,1,4,1,1,3,3,2,2,6,3,4,4,2,2,19,3,7,3,3,3,5,1,8,7,4,1,10,6,10,6,3,3,0,0,0,2,3,3,6,13,22,10,9,4,3,2,1,4,3,4,5,0,12,4,22,36,2,1,1,0,1,1,3,1,1,1,1,0,1,1,1,1,6,1,2,5,1,1,6,2,1,1,5,4,2,4,1],
'Derekh Chayyim': [[19,19,7,5,13,4,3,4,2,7,5,5,6,2,6,5,9,35],[26,16,2,11,15,6,15,15,43,11,3,2,9,26,6,11],[27,30,19,12,7,20,12,4,14,15,10,7,27,32,20,9,21,12],[22,12,4,37,21,6,8,7,13,9,17,9,31,17,14,10,16,4,12,17,25,32],[26,16,15,22,17,31,8,15,21,6,5,3,7,9,16,20,10,12,18,15,23,5,18],[43,15,10,6,8,86,17,14,23,28,48]],
# Peri Tzadik nodes
'Peri Tzadik, Sefer Kedushat Shabbat': [8,8,9,12,9,9,33],
'Peri Tzadik, Bereshit': [1,2,1,2,1,1,2,1,1,1,1,1,1,1,3],
'Peri Tzadik, Noach': [1,2,1,3,1,1,2,1,1,3],
'Peri Tzadik, Lech Lecha': [1]*11,
'Peri Tzadik, Vayera': [6,1,1,1,1,1,1,2,1,1],
'Peri Tzadik, Chayei Sara': [3,1,1,1,2,1,2,1,2,2,1],
'Peri Tzadik, Toldot': [4,2,2,2,1,1,3,1,3,3],
'Peri Tzadik, Vayetzei': [1,2,3,2,1,1,2,1,1,4],
'Peri Tzadik, Vayishlach': [5,1,1,3,1,2,1,1,2,1,3],
'Peri Tzadik, Vayeshev': [1,1,2,1,1,1,1,2,1,1,1,2,1],
'Peri Tzadik, Chanukah': [4,5,1,1,2,1,1,1,3,1,1,1,2,4,3,2,1,1,1,1,2,2,1,1,6],
'Peri Tzadik, Miketz': [1,1,1,2,1,3,1,1,1,1,1,1,1,3],
'Peri Tzadik, Vayigash': [1,1,1,1,1,1,2,1,1,1,1,2,2,1,1,1,3],
'Peri Tzadik, Vayechi': [7,1,2,1,1,1,1,1,1,2,1,1,1,1,2,1,5],
'Peri Tzadik, Shemot': [3,1,12,1,1,1,1,1,1,3,3],
'Peri Tzadik, Vaera': [2,1,1,1,1,1,1,1,2,1,1,1,1,1,1,1,3],
'Peri Tzadik, Bo': [1,2,1,1,1,1,1,1,1,1,1,3],
'Peri Tzadik, Beshalach': [2,1,1,1,1,1,1,1,1,1,1,1,1,3],
'Peri Tzadik, Tu BiShvat': [2,2,1,1,1],
'Peri Tzadik, Yitro': [2,16,2,1,1,1,1,1,1,1,1,1,3],
'Peri Tzadik, Mishpatim': [1,2,1,1,1,2,1,1,1,1,1,3],
'Peri Tzadik, Parshat Shekalim': [6,1,1,1,1,1,2,1,1,1,1,1,1,1,1],
'Peri Tzadik, Rosh Chodesh Adar': [1,3,1,1,1,1,1,1,1,3,1],
'Peri Tzadik, Purim Katan': [1,1],
'Peri Tzadik, Rosh Chodesh Adar II': [2,1],
'Peri Tzadik, Terumah': [1,2,1,1,1,1,1,1,1,1,1,1,3],
'Peri Tzadik, Tetzaveh': [1,1,1,1,1,1,1,1,1,1,1,2],
'Peri Tzadik, Parshat Zachor': [1,1,1,1,1,1,1,1,3,1,2,2,1],
'Peri Tzadik, Purim': [2,3,1,1,1,1,1,1],
'Peri Tzadik, Ki Tisa': [1,1,1,1,1,1,2,1,1,1],
'Peri Tzadik, Parshat Parah': [1,1,1,1,1,1,3],
'Peri Tzadik, Vayakhel': [1]*11,
'Peri Tzadik, Pekudei': [1,1,1,1,1,1,1,1,2,1],
'Peri Tzadik, Parshat HaChodesh': 10,
'Peri Tzadik, Vayikra': [2,1,1,1,2,1,3,1,3,2],
'Peri Tzadik, Rosh Chodesh Nisan': [3,2,1],
'Peri Tzadik, Tzav': [1,1,1,1,2,3,1,3,2,1],
'Peri Tzadik, Shabbat HaGadol': [3,1,1,1,3,1,1,1,2,1,1,1],
'Peri Tzadik, Pesach': [4,1,1,2,2,1,1,1,2,1,3,1,3,1,3,1,1,1,2,1,4,3,2,2,1,2,1,1,2,1,1,1,1,2,2,1,1,1,2,1,1,2,2,3,1,2,3,1,1,2,1,1,2,5],
'Peri Tzadik, Shmini': [1,1,1,1,2,1,1,3,2,1,1],
'Peri Tzadik, Tazria': [2,1,1,2,1,2,1,1,3,1,1],
'Peri Tzadik, Metzora': [3,1,1,1,1,4,1,1,1,1],
'Peri Tzadik, Achrei Mot': [1,1,1,2,1,1,4,1,1,1,1,1],
'Peri Tzadik, Kedoshim': [3,1,2,1,1,2,1,3,1,2,2,1,1,3],
'Peri Tzadik, Emor': [1,2,3,1,1,2,1,1,1,1,2,1,1,1],
'Peri Tzadik, Lag BaOmer': [1,1,2,2,1,2,1,4],
'Peri Tzadik, Behar': [1,1,1,1,5,1,1,2,2,1,1,1,2,1,1,1,1],
'Peri Tzadik, Bechukotai': [2,1,2,3,1,1,1,1,1,2,1,1,1,4],
'Peri Tzadik, Bamidbar': [2,2,2,1,2,3,1,3,1,1,2,1,1,1,1,1,1,2],
'Peri Tzadik, Rosh Chodesh Sivan': [2,2,3,4,3],
'Peri Tzadik, Shavuot': [2,2,2,2,1,2,6,1,2,2,2,1,1,1,2,3,2,2,1,1,1,1,2,1,1,1],
'Peri Tzadik, Nasso': [4,3,3,1,2,3,1,1,1,3,2,1,1,1,2,1,1,1,2],
"Peri Tzadik, Beha'alotcha": [4,1,2,1,3,2,1,2,2,4,3,2,1,1],
"Peri Tzadik, Sh'lach": [1,2,1,1,2,1,2,2,1,4,1,1,1,3,2],
'Peri Tzadik, Rosh Chodesh Tammuz': [4,2,2,3,2],
'Peri Tzadik, Korach': [3,1,2,3,2,2,1,4,1,1,2,1,2,1,2,2,1],
'Peri Tzadik, Chukat': [1,1,1,2,1,2,1,2,1,3,1,1,1,1,1,1],
'Peri Tzadik, Balak': [2,3,3,1,1,1,2,2,1,3,1,2,2,3,1],
'Peri Tzadik, Pinchas': [1,1,2,1,1,2,1,1,1,1,1,2,3,2,2,3,1,2,2],
'Peri Tzadik, Matot': [2,4,1,2,1,1,1,3,1,1,1,1,1,2],
'Peri Tzadik, Masei': [2,2,3,1,2,5,1,2,2,1,4,1,2,2,1],
'Peri Tzadik, Rosh Chodesh Av': [2,2,1,2,1,1,2],
'Peri Tzadik, Devarim': [2,2,2,2,1,2,1,2,2,2,3,3,2,2,1,1,5],
'Peri Tzadik, Vaetchanan': [2,2,2,1,3,3,1,2,1,2,1,2,1,1,2,1,1,1,2,1,1],
'Peri Tzadik, Eikev': [1,3,3,1,2,1,1,1,2,1,1,1,2,1,1,1,1,1,1],
"Peri Tzadik, Re'eh": [1,1,1,1,1,2,3,2,3,3,1,1,1,1,1,2],
'Peri Tzadik, Rosh Chodesh Elul': [3,3,4,2,1],
'Peri Tzadik, Shoftim': [2,2,1,1,2,1,1,1,2,1,1,1,2,2,2,1,1],
'Peri Tzadik, Ki Teitzei': [2,2,1,1,1,2,1,1,1,1,2,3,1,2,3,3,3],
'Peri Tzadik, Ki Tavo': [1,1,2,2,1,3,3,3,1,2,3,3,3,3,2,3,2],
'Peri Tzadik, Nitzavim': [1,2,2,1,3,4,3,1,1,2,1,1,1,1,1,1,1,2],
'Peri Tzadik, Rosh Hashanah': [1,1,2,1,1,3,2,2,2,1,1,2,3,2,1,1,2,2,1,1,1,1,1,2,1,1,2,1,3],
'Peri Tzadik, Motzei Yom Kippur': [1,1,1,1,2,1,1,1,1,1,1,2],
"Peri Tzadik, Ha'Azinu": [3]+[1]*12,
'Peri Tzadik, Sukkot': [1,1,1,1,1,1,2,1,1,2,1,2,2,1,1,2,1,1,1,1,1,2,3,1,1,1,2,2,2,1,2,1,1,1,1,1,1,1,1,1,1,1,1,2,1,1,1,1,1,1,1,1,1],
}

def check(ref):
    """Return the deepest valid form of ref, or None if its first address is out of range or the title is unchecked."""
    import re
    m = re.match(r'^(.*?) (\d+)(?::(\d+))?(?::(\d+))?$', ref)
    if not m: return ref
    t = m.group(1)
    if t not in SH: return ref
    s = SH[t]; a = int(m.group(2)); b = m.group(3) and int(m.group(3)); c = m.group(4) and int(m.group(4))
    if isinstance(s, int):
        return ref if (1 <= a <= s and not b) else (None if a > s else '%s %d' % (t, a))
    if a < 1 or a > len(s): return None
    ch = s[a-1]
    if isinstance(ch, list):
        if not ch: return None
        if not b: return '%s %d' % (t, a)
        if b > len(ch) or ch[b-1] == 0: return '%s %d' % (t, a)
        if c and c > ch[b-1]: return '%s %d:%d' % (t, a, b)
        return ref
    if ch == 0: return None
    if b and b > ch: return '%s %d' % (t, a)
    return ref
