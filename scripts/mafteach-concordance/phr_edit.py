# English captions for the top recurring phrases, display fixes for truncated phrases, and noise to drop.
import json,gzip,re,collections
S='/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/mafteach/'
FULL={'תורה שבעל':'תורה שבעל פה','קודשא בריך':'קודשא בריך הוא','קדשא בריך':'קדשא בריך הוא'}
DROP=set('''בפני עצמו|בפני עצמה|זהו ענין|ענין הזה|הדבר הזה|לכן נקרא|אולי הכונה|אינו יודע|אינו רוצה|אינו עושה|אני אומר|לדקדק למה|כענין שאיתא|הביא דברי|דברי רשי|פירש רשי|פרש רשי|בפרק קמא|הך ברייתא|הך בריתא|ודי למבין|לעת עתה|כח הזה|זמן הזה|שלש פעמים|שתי פעמים|יום ראשון|יום הראשון|יום השלישי|ראשון פרשת|ששת ימי|שבעת ימי|ששת ימים|שבעה ימים|שבעת ימים|שבעת הימים|ראש בני|הזה לכם|ואל תעשה|יהודה אומר|רבי שמעון בן|רבי יהושע בן|רבי יוחנן בן|יוחנן בן נורי|בן אברהם|בן יאיר|בן אלעזר|שש מאות|שלש מאות|עשרה שנה|שלש שנים|שבע שנים|ארבעים ושמונה|עשרים וארבעה|מאתים וארבעים|לשון רבים|לשון יחיד|דברי הכל|דברי רבי|אדם עומד|אדם מצדו|אלו השנים|דא איהו|אלין אינון|למה נקרא|לזה נקרא|אתה מוצא|הכתוב תהלים|רומז למדת|אות ואו|אני אני|אלו הדברים|הדברים האלה|בתוך הבית|יום שמיני|ימי החג|בית חדש|בינו לבין|יד קדשו|לבות בני|עשרה מדות|ועד עולם|כמנהגו נוהג|תורה לישראל|נתנה תורה|למעלה מתפיסת|והיה ביום|יגן עלינו|ואברהם זקן|רבי שמואל|השם אלהי|אלהי ישראל|בנין בית|בן יוסף|לקוטי תורה'''.split('|'))
EN={'כבוד שמים':'the honor of Heaven','תורה שבעל':'the Oral Torah','ליל שבת':'Friday night (leil Shabbos)','כוכבים ומזלות':'stars and constellations (idolatry)','בני ישראל':'the Children of Israel',
'רבי יהודה':'Rabbi Yehudah','סעודת ליל שבת':'the Friday-night Shabbos meal','קודשא בריך':'the Holy One, blessed be He (Aramaic)','קדשא בריך':'the Holy One, blessed be He (Aramaic)','רבי שמעון':'Rabbi Shimon',
'ששה סדרים':'the six orders of the Mishnah','רבי יוסי':'Rabbi Yosi','יום הכפורים':'Yom Kippur','בני אדם':'human beings','מדת מלכות':'the attribute of Malchus (kingship)','יום השבת':'the Shabbos day',
'צורת אדם':'the human form','נפשות ישראל':'the souls of Israel','כלי חרס':'earthenware vessels','יוסף הצדיק':'Yosef HaTzaddik','קדשת שבת':'the holiness of Shabbos','קדושת שבת':'the holiness of Shabbos','קדשת השבת':'the holiness of Shabbos',
'פותח טפח':'an opening of a handbreadth (tumas ohel)','רבי אלעזר':'Rabbi Elazar','אבות הטומאה':'primary sources of impurity','מצות עשה':'positive commandments','מקבל טומאה':'susceptible to impurity','מקבל טמאה':'susceptible to impurity','קבלת טומאה':'becoming susceptible to impurity',
'כלל ישראל':'the community of Israel (Klal Yisrael)','כלי קבול':'a receptacle (vessel with a hollow)','כלי קיבול':'a receptacle (vessel with a hollow)','בית קבול':'a receptacle','מדת החסד':'the attribute of Chesed','פנים בפנים':'face to face',
'פרי מגדים':'the Pri Megadim','פני השם':'the face of Hashem','זכר צדיק':'the memory of the tzaddik','יהי אור':'"Let there be light"','לב האדם':'the heart of man','בלב האדם':'in the heart of man','ימי המעשה':'the weekdays (days of work)',
'אינו מטמא':'does not transmit impurity','לשם שמים':'for the sake of Heaven','חג הפסח':'the festival of Pesach','לב ישראל':'the heart of Israel','בלב ישראל':'in the heart of Israel','לבות ישראל':'the hearts of Israel','מדת הגבורה':'the attribute of Gevurah',
'ים סוף':'the Reed Sea','סטרא אחרא':'the Sitra Achra (the other side)','קדשת הברית':'the holiness of the covenant (bris)','נפש מישראל':'a Jewish soul','עניני עולם הזה':'the affairs of this world','ראש חדש':'Rosh Chodesh',
'כלי מתכות':'metal vessels','ישוב הדעת':'a settled mind','יום השביעי':'the seventh day','חיי עולם':'eternal life','השם אלהיך':'Hashem your G-d','חיי שרה':'Chayei Sarah','ברר עצמו':'clarified himself','יום השמיני':'the eighth day',
'בל תוסיף':'"do not add" (bal tosif)','מתניתין דהכא':'the Mishnah here','שמים וארץ':'heaven and earth','צוה השם':'Hashem commanded','רבי יצחק':'Rabbi Yitzchak','עצם כשעורה':'a bone the size of a barley grain','חג הסכות':'the festival of Sukkos',
'תקוני הזהר':'Tikkunei Zohar','בתקוני הזהר תקון':'in Tikkunei Zohar, tikkun','זהר תקון':'Zohar, tikkun','משנה למלך':'the Mishneh LaMelech','מדת המלכות':'the attribute of Malchus','טורי זהב':'the Turei Zahav (Taz)','מטמא באהל':'transmits impurity in a tent (ohel)',
'נר מצוה':'a mitzvah is a lamp','חג השבועות':'the festival of Shavuos','רעיא מהימנא':'Ra\'aya Mehemna (the faithful shepherd)','כולי עלמא':'everyone agrees','שלשה דברים':'three things','נודע ביהודה':'the Noda BiYehudah','חות דעת':'the Chavos Daas',
'אינו חוצץ':'does not interpose','חוצץ בפני':'interposes against','שלחן ערוך':'the Shulchan Aruch','אהל מועד':'the Tent of Meeting','דברי הימים':'Divrei HaYamim (Chronicles)','רבי יהודה אומר':'Rabbi Yehudah says','תורת כלי':'the status of a vessel',
'מלאכי השרת':'the ministering angels','דעת האדם':'human understanding','קל וחומר':'a fortiori (kal vachomer)','קל וחמר':'a fortiori (kal vachomer)','אור הראשון':'the first light','עובד כוכבים':'an idolater','עובד כוכבים ומזלות':'an idolater',
'עול מלכות שמים':'the yoke of the kingdom of Heaven','קבלת עול מלכות שמים':'accepting the yoke of the kingdom of Heaven','קבלת התורה':'receiving the Torah','מדת יצחק':'the attribute of Yitzchak','טובת עין':'a generous eye','סופי תבות':'final letters of words',
'אני השם':'"I am Hashem"','מעשים טובים':'good deeds','צמצם עצמו':'contracted Himself (tzimtzum)','קבל עליו':'took upon himself','פעלת אדם':'human action','אבר מן החי':'a limb from a living animal','בשר ודם':'flesh and blood',
'רבי חנינא':'Rabbi Chanina','טוב מאד':'"very good" (tov me\'od)','נברא העולם':'the world was created','אחרי מות':'Acharei Mos','בית יעקב':'the house of Yaakov / the Beis Yaakov','בריאת עולם':'the creation of the world','השם אלהי ישראל':'Hashem, G-d of Israel',
'רב יהודה':'Rav Yehudah','אינו מקבל':'does not receive (impurity)','אברהם ויצחק':'Avraham and Yitzchak','מטמא במגע':'transmits impurity by touch','השם הקדוש':'the holy Name','יהושע בן לוי':'Rabbi Yehoshua ben Levi','תחית המתים':'the resurrection of the dead',
'בחקתי תלכו':'"If you walk in My statutes" (Bechukosai)','ראשי תיבות':'initial letters (roshei teivos)','בית דוד':'the house of David','מצות סכה':'the mitzvah of sukkah','עלמא עלאה':'the upper world','ארבע אמות':'four amos','מדת יוסף':'the attribute of Yosef',
'מדת יוסף הצדיק':'the attribute of Yosef HaTzaddik','כבוד מלכותו':'the glory of His kingdom','שרש קדשת':'the root of the holiness of','משכב ומושב':'lying and sitting (midras impurity)','יראת השם':'fear of Hashem','יהי רצון':'may it be [Your] will',
'פרי חדש':'the Pri Chadash','יכזבו מימיו':'whose waters do not fail','מדת היסוד':'the attribute of Yesod','עבודת האדם':'man\'s service [of Hashem]','רוח הקדש':'ruach hakodesh (divine inspiration)','יסוד אבא':'Yesod of Abba',
'שמעון בן יוחאי':'Rabbi Shimon bar Yochai','העולם כלו':'the whole world','היו ישראל':'Israel were','במי השלוח':'in the Mei HaShiloach','במי השלח':'in the Mei HaShiloach','נפש האדם':'the soul of man','נחלת יעקב':'the inheritance of Yaakov',
'אכילת מצה':'eating matzah','חוצה לארץ':'outside the Land of Israel','מעשה המצות':'the performance of mitzvos','אבות הקדושים':'the holy Patriarchs','בית המדרש':'the beis midrash','עץ חיים':'the Tree of Life / Etz Chaim','פתיל תכלת':'a thread of techeiles',
'תורה אור':'Torah Or','שמעון בן גמליאל':'Rabban Shimon ben Gamliel','זעיר אפין':'Zeir Anpin','רבי יוחנן בן נורי':'Rabbi Yochanan ben Nuri','הארת פנים':'the shining of the countenance','ארך ימים':'length of days','ארץ כנען':'the land of Canaan',
'המליך אות':'"He made the letter … king" (Sefer Yetzirah)','החדש הזה':'"This month [shall be for you]"','החדש הזה לכם':'"This month shall be for you"','שורת הדין':'the letter of the law','עמק הלב':'the depth of the heart','רבי אבא':'Rabbi Abba',
'מגן אברהם':'the Magen Avraham','דבריו הקדושים':'his holy words','תשועת עולמים':'eternal salvation','כרתי ופלתי':'the Kreisi uPleisi','מדבר סיני':'the wilderness of Sinai','הארץ ומלואה':'the earth and its fullness','האלהי רבי יצחק':'the G-dly Rabbi Yitzchak (the Arizal)',
'וזאת הברכה':'VeZos HaBerachah','הארץ כבודו':'"the earth [is full of] His glory"','מדה במדה':'measure for measure','אור פנימי':'inner light','רבי זירא':'Rabbi Zeira','בני אהרן':'the sons of Aharon','תכלית הטוב':'the ultimate good',
'כח עבודה':'the power of avodah','בנין בית המקדש':'the building of the Beis HaMikdash','בעל הבית':'the householder','יסוד עולם':'foundation of the world','צדיק יסוד עולם':'"the tzaddik is the foundation of the world"','תקנת חכמים':'a rabbinic enactment',
'סדר טהרות':'Seder Taharos','נרו יאיר':'may his light shine','חתם סופר':'the Chasam Sofer','תבואות שור':'the Tevuos Shor','נפש ישראל':'the soul of Israel','יראת שמים':'fear of Heaven','מדת יעקב':'the attribute of Yaakov','פרט נפש':'the individual soul',
'קול שופר':'the sound of the shofar','אדם וכלים':'people and vessels','כח בחירה':'the power of free choice','כח הבחירה':'the power of free choice','גוי גדול':'a great nation','שתי הלחם':'the two loaves (shtei halechem)','השם אלהים':'Hashem Elokim',
'אלה פקודי המשכן':'"These are the accounts of the Mishkan"','שכבת זרע':'seed (emission)','אתה עמדי':'"you are with Me"','כלפי שמיא':'toward Heaven','פניו אליך':'"His face to you"','מדת מלכות שמים':'the attribute of the kingdom of Heaven',
'רבי אברהם':'Rabbi Avraham','תקיעת שופר':'blowing the shofar','עולם ועד':'forever and ever','מדת היראה':'the attribute of fear (yirah)','לך השם':'"Yours, Hashem"','חטא אדם':'the sin of Adam','מעשה העגל':'the sin of the Golden Calf',
'אכילה ושתיה':'eating and drinking','ימות המשיח':'the days of Mashiach','אהבת הנותן':'love of the Giver','עצמות יוסף':'the bones of Yosef','דבר טוב':'a good thing','כתב יד קדשו':'his holy handwriting','יגיע כפיו':'the labor of his hands','יגיע כפיך':'the labor of your hands',
'בכתבי הארי':'in the writings of the Arizal','בכתבי האלהי':'in the writings of the G-dly [Arizal]','הקמת המשכן':'the erection of the Mishkan','משנה תורה':'Mishneh Torah','מחית עמלק':'wiping out Amalek','ימים טובים':'festivals (Yamim Tovim)','חג המצות':'the festival of Matzos',
'רצון הפשוט':'the simple will','דרך הטבע':'the way of nature','סור מרע':'"turn from evil"','שמא קדישא':'the holy Name (Aramaic)','תשיב משבת':'"If you restrain your foot on Shabbos"','תשיב משבת רגלך':'"If you restrain your foot on Shabbos"','משיח בן יוסף':'Mashiach ben Yosef',
'ויקחו לי תרומה':'"Let them take for Me an offering"','מלאכת המשכן':'the work of the Mishkan','דבר מצוה':'a matter of mitzvah','דברי חכמים':'the words of the Sages','רב יצחק':'Rav Yitzchak','רבי משה':'Rabbi Moshe','רבי יוסי אומר':'Rabbi Yosi says',
'הכהן הגדול':'the Kohen Gadol','בינו לבין עצמו':'between himself and himself (privately)','הכניס עצמו':'brought himself in','החיים שער':'Etz Chaim, gate (sha\'ar)','אתם נצבים':'Atem Nitzavim','ברא אלה':'"[Who] created these"','שמע ישראל':'Shema Yisrael',
'יהיה לעתיד':'will be in the future','אנשי כנסת הגדולה':'the Men of the Great Assembly','ברית מילה':'bris milah','שרש החיים':'the root of life','מחנה ישראל':'the camp of Israel','ששים רבוא':'six hundred thousand [souls]','ימי בראשית':'the days of Creation',
'ארבעה מינים':'the four species','שופר גדול':'the great shofar','תורת אמת':'Toras Emes / a Torah of truth','אליו השם':'Hashem [appeared] to him','אלה הדברים':'Eileh HaDevarim','לעתיד לבוא':'in the time to come','לפני ולפנים':'the innermost sanctum',
'שב ואל תעשה':'passive non-action (shev v\'al ta\'aseh)','בשב ואל תעשה':'by passive non-action','קום ועשה':'active doing (kum va\'aseh)','דברי רבותינו':'the words of our Rabbis','וידבר השם':'"And Hashem spoke"','עבודת ישראל':'the service of Israel','כבוד השם':'the honor of Hashem',
'שבט יהודה':'the tribe of Yehudah','באי הארץ':'those entering the Land','לשון הקדש':'the holy tongue','פני משה':'the face of Moshe','יתן השם':'may Hashem grant','אורח חיים':'Orach Chaim','ירא אלהים':'G-d-fearing','כסא הכבוד':'the Throne of Glory',
'עלמא תתאה':'the lower world','שערי בינה':'the gates of understanding','חמשים שערי בינה':'the fifty gates of understanding','אילנא דחיי':'the Tree of Life (Aramaic)','וירא אליו':'Vayeira','חוץ למחנה':'outside the camp','כח האדם':'human power',
'עבר הירדן':'across the Jordan','אדם מכיר':'a person recognizes','מחצית השקל':'the half-shekel','אב בית':'father\'s house','ימי הספירה':'the days of the Omer count','צדיק גמור':'a complete tzaddik','כסף וזהב':'silver and gold','פחד יצחק':'the Fear of Yitzchak',
'שלשה טפחים':'three handbreadths','בהמה טמאה':'an impure animal','לדורי דורות':'for all generations','דבר השם':'the word of Hashem','כריתת ברית':'making a covenant','כח השם':'the power of Hashem','השם אלהיכם':'Hashem your G-d','רצוף אהבה':'"inlaid with love"',
'עשה טוב':'"do good"','ולקחתם לכם':'"And you shall take for yourselves"','צלא דמהימנותא':'the shade of faith (the sukkah)','נר חנכה':'the Chanukah lamp','ראש בני ישראל':'the count of the Children of Israel','אלהי אברהם':'the G-d of Avraham',
'עבודת כוכבים':'idolatry','תזריע וילדה זכר':'"conceives and bears a male" (Tazria)','בשר בחלב':'meat and milk','ממחרת השבת':'"the day after the Shabbos"','רצון העליון':'the Supreme Will','דרך משל':'by way of parable','אור זרוע':'Ohr Zarua',
'מגע ומשא':'contact and carrying','אור חוזר':'returning light','סעודת':'meal','שלש עשרה מדות':'the thirteen attributes [of mercy]','פנחס בן יאיר':'Rabbi Pinchas ben Yair','זכותו יגן עלינו':'may his merit protect us','מעתה ועד עולם':'from now and forever',
'נתנה תורה לישראל':'the Torah was given to Israel','למעלה מתפיסת האדם':'beyond human grasp','למעלה מתפיסת אדם':'beyond human grasp','לבות בני ישראל':'the hearts of the Children of Israel','רבי שמואל בר':'Rabbi Shmuel bar','עולם כמנהגו נוהג':'"the world follows its course"',
'והיה ביום ההוא':'"And it shall be on that day"','מאתים וארבעים ושמונה':'two hundred forty-eight [limbs / mitzvos]','שבעת ימי החג':'the seven days of the festival','אור שבעת הימים':'the light of the seven days','עצמות יוסף עמו':'"the bones of Yosef with him"','ואברהם זקן בא בימים':'"And Avraham was old, advanced in days"'}
BOOK=set('פרי מגדים|משנה למלך|טורי זהב|נודע ביהודה|חות דעת|שלחן ערוך|דברי הימים|משנה תורה|תורה אור|אור זרוע|עץ חיים|מגן אברהם|פרי חדש|חתם סופר|תבואות שור|אורח חיים|תקוני הזהר|רעיא מהימנא|במי השלוח|במי השלח|בית יעקב|תורת אמת|החיים שער'.split('|'))   # book names: no English, so they never shadow a source by name
for b in BOOK: EN.pop(b,None)
DROP|={'זהר תקון','בתקוני הזהר תקון'}
T=json.load(open(S+'concordance-terms.json'))
cnt=collections.Counter(); 
for l in gzip.open(S+'concordance.jsonl.gz','rt'):
    e=json.loads(l); cnt[e.get('T')]+=1
byhe={t['he']:t for t in T if t['type']=='phrase'}
# a phrase that nearly always occurs inside a longer kept phrase adds nothing
for h,t in byhe.items():
    n=cnt[t['id']]
    for b,u in byhe.items():
        if b!=h and ' '+h+' ' in ' '+b+' ' and cnt[u['id']]>=0.85*n and b not in DROP: DROP.add(h); break
dropid={byhe[h]['id'] for h in DROP if h in byhe}
out=[];cap=0
for t in T:
    if t['id'] in dropid: continue
    if t['type']=='phrase':
        if t['he'] in EN and not t.get('en'): t['en']=EN[t['he']]; cap+=1
        if t['he'] in FULL: t['he']=FULL[t['he']]
    out.append(t)
# no English where the printed index already has the heading: the question matcher would see two headings for one idea
G=json.load(open(S+'glossary.json'))['terms']; nm=lambda x:re.sub(r'[^a-z ]','',re.sub(r'\(.*?\)','',x.lower())).replace('the ','').strip()
gen={nm(g.get('en') or '') for g in G if g.get('en')}; ghe={re.sub(r'[\u0591-\u05C7]','',g['he']) for g in G}
for t in out:
    if t['type']=='phrase' and t.get('en') and (nm(t['en']) in gen or t['he'] in ghe): t['en']=''
json.dump(out,open(S+'concordance-terms.json','w'),ensure_ascii=False,separators=(',',':'))
kept=0
with gzip.open(S+'concordance.jsonl.gz.new','wt') as f:
    for l in gzip.open(S+'concordance.jsonl.gz','rt'):
        e=json.loads(l)
        if e.get('T') in dropid: continue
        f.write(l); kept+=1
import os; os.replace(S+'concordance.jsonl.gz.new',S+'concordance.jsonl.gz')
print('dropped',len(dropid),'captioned',cap,'terms',len(out),'entries kept',kept, 'missing EN keys',[k for k in EN if k not in byhe][:8])
