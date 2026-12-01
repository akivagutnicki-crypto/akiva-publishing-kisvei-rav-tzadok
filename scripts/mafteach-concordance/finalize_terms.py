import json,re,collections
exec(open('concepts.py').read().split("P=[json.loads")[0])
L=json.load(open('phr_final.json')); SEEDS=json.load(open('seeds.json'))
known={' '.join(k) for k in FORMS}
fin=lambda w:w[:-1]+{'כ':'ך','מ':'ם','נ':'ן','פ':'ף','צ':'ץ'}.get(w[-1],w[-1])
unfin=lambda s:' '.join(toks(s))
def strips(g):
    w=g.split(); out=[g]
    for p in PRE[1:]:
        if w[0].startswith(p) and len(w[0])-len(p)>=2: out.append(' '.join([w[0][len(p):]]+w[1:]))
    return out
kept={}
for k,c,b,forms in L:
    s=[unfin(x) for x in strips(k)]
    if any(x in known for x in s): continue
    base=next((x for x in s[1:] if x in kept),None)
    if base: kept[base][1]+=c; continue
    kept[s[0]]=[k,c,b]
# remove forms whose word count 2 and one word is a person-honorific fragment like 'בריך' alone handled
print(len(kept))
EXTRA_EN={'קודשא בריך':'The Holy One, blessed be He (Kudsha Brich Hu)','סטרא אחרא':'The Other Side (sitra achra)','תפיסת אדם':'Human grasp (tefisas adam)','כנסת ישראל':'Knesses Yisrael'}
terms=[]
for i,(nk,(k,c,b)) in enumerate(sorted(kept.items(),key=lambda z:-z[1][1])):
    terms.append(dict(kind='topic',type='phrase',he=k,forms=[nk],en=EXTRA_EN.get(k,''),auto=True))
# seeds: their own forms, English and transliteration
SEN={'ברוב חכמה רב כעס':('"In much wisdom is much anger" (Koheles 1:18)',['brov chochmah rav kaas','berov chochma rav kaas'],['berov chokhma rav ka\'as']),
 'מגו חשוכא נהורא (תחלה חושך ואחר כך אור)':('Light from within darkness: first darkness, then light',['migo chashuchah nehora','mi-go chashucha','techilah choshech v\'achar kach ohr','yisron ha\'or min hachoshech','reisha chashucha'],['mi-go hashukha nehora','yitron ha-or min ha-hoshekh']),
 'ידיעה ובחירה':('Divine knowledge and free choice',['yediah ubechirah','yediyah u\'bechira','hakol tzafui','yedia and bechira'],['yedi\'a u-vehira']),
 'שם הוי"ה ושם אלקים':('The names Havayah (Hashem) and Elokim',['Havayah and Elokim','shem Havaya','Adoshem and Elokim','Hashem versus Elokim','Elokim'],['Havaya ve-Elohim','YKVK and Elokim']),
 'עתיקא קדישא / עתיק יומין':('Atika Kadisha, the Ancient One',['Atika','Atika Kadisha','Atik Yomin','Atika Kaddisha'],['Atiqa Qadisha']),
 'טל (טלא דבדולחא)':('Tal, the dew (tala d\'bedolcha, the dew of revival)',['tal','tala','tala d\'bedolcha','tal shel techiyah','tal techiya'],['tal tehiyah']),
 'כתר עליון':('Keser Elyon, the supreme crown',['Keser Elyon','Kesser Elyon','Kisra Ila\'ah','Keser'],['Keter Elyon','Keter']),
 'מזל (מזלא, נוצר חסד ונקה)':('Mazal (the flow from above; notzer chesed, v\'nakeh)',['mazal','mazla','mazel','notzer chesed'],['mazal']),
 'אבא ואמא (חכמה ובינה)':('Abba and Imma (Chochmah and Binah)',['Abba v\'Imma','Abba and Ima','Aba v\'Ima','Chochmah u\'Binah','Abba ve Imma'],['Abba ve-Imma','Hokhma u-Vina']),
 'זעיר אנפין ונוקבא':('Zeir Anpin and Nukva',['Zeir Anpin','Z"A','Zeir Anpin v\'Nukva','dechar v\'nukva'],['Ze\'ir Anpin']),
 'אריך אנפין':('Arich Anpin',['Arich Anpin','Arikh Anpin'],['Arikh Anpin']),
 'רבי שמעון בר יוחאי':('Rabbi Shimon bar Yochai (Rashbi)',['Rashbi','Shimon bar Yochai','Reb Shimon','Shimon bar Yochai'],['Shim\'on bar Yohai']),
 'רבי עקיבא':('Rabbi Akiva',['Rabbi Akiva','Reb Akiva','Akiva'],['Rabbi Aqiva']),
 'רבי ישמעאל':('Rabbi Yishmael',['Rabbi Yishmael','Reb Yishmoel'],['Rabbi Ishmael']),
 'רבי מאיר':('Rabbi Meir',['Rabbi Meir','Reb Meir'],['Rabbi Me\'ir']),
 'רבי יהושע בן לוי':('Rabbi Yehoshua ben Levi',['Rabbi Yehoshua ben Levi','Riv"al'],['Rabbi Joshua ben Levi']),
 'רבי יוחנן בן זכאי':('Rabbi Yochanan ben Zakkai',['Rabbi Yochanan ben Zakai','Rabban Yochanan ben Zakkai'],['Yohanan ben Zakkai']),
 'רבי אליעזר הגדול':('Rabbi Eliezer (the Great)',['Rabbi Eliezer','Reb Eliezer','Rabbi Eliezer Hagadol'],['Rabbi Eli\'ezer']),
 'רבי יהודה הנשיא':('Rabbi Yehudah HaNasi (Rebbi, Rabbeinu HaKadosh)',['Rebbi','Rabbeinu Hakadosh','Rabbi Yehuda Hanasi'],['Rabbi Judah the Prince']),
 'הלל ושמאי':('Hillel and Shammai (Beis Hillel and Beis Shammai)',['Hillel and Shammai','Beis Hillel','Beis Shammai'],['Beit Hillel','Beit Shammai']),
 'אביי ורבא':('Abaye and Rava',['Abaye','Rava','Abaye v\'Rava'],['Abbaye']),
 'ריש לקיש':('Reish Lakish',['Reish Lakish','Resh Lakish','Shimon ben Lakish'],['Resh Laqish']),
 'עלה במחשבה':('"It arose in thought" (what arose in Hashem\'s thought first)',['alah bemachshava','olah b\'machshava','b\'machshava techila'],['ala be-mahshava']),
 'תפיסת האדם (למעלה מתפיסת אדם)':('Human grasp and what is beyond it (tefisas adam)',['tefisas adam','tfisas ha\'adam','tefisat adam'],['tefisat ha-adam']),
 'מעילא לתתא ומתתא לעילא':('From above to below and from below to above (isarusa d\'lesata)',['me\'eila l\'sata','isarusa dilsata','is\'arusa d\'le\'eila','arousal from below'],['it\'aruta de-letata'])}
FIX={'ר"ע','א"א','ז"א','רבא','ונקה','כתר','מזל','טלא','או"א','רב כעס','ברב חכמה','שם אלקים','שם אלהים'}   # forms too ambiguous alone
for he,forms in SEEDS.items():
    en,ashk,sef=SEN[he]
    fs=[f for f in forms if f not in FIX] or forms[:1]
    if he.startswith('מזל'): fs+= ['מזלא']
    if he.startswith('כתר'): fs=['כתר עליון','כתרא עלאה']
    terms.append(dict(kind='topic',type='person' if he.startswith(('רבי','ריש','אביי','הלל')) else 'concept',he=he,forms=[unfin(f) for f in fs],en=en,ashk=ashk,sef=sef,seed=True))
json.dump(terms,open('new_terms.json','w'),ensure_ascii=False)
print('phrases',sum(1 for t in terms if t.get('auto')),'seeds',sum(1 for t in terms if t.get('seed')))
