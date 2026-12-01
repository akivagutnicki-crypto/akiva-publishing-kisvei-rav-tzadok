"""Update only the print bookshop portions of a restored Pages publication."""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
ASSETS = Path(__file__).resolve().parents[1] / "dist" / "editions"
def load(name):
    return json.loads((ASSETS / (name + ".json")).read_text())["books"]
def esc(value):
    return html.escape(str(value), quote=True)
def replace_section(page, identifier, markup):
    pattern = r'<section\b[^>]*\bid="' + re.escape(identifier) + r'"[^>]*>.*?</section>'
    page, count = re.subn(pattern, lambda _: markup, page, flags=re.S)
    assert count == 1, identifier
    return page

additions = load("storefront-editions")
seasonal = load("catalog")
dover = load("dover-tzedek")
takanas = [book for book in load("print-refresh") if book["slug"].startswith("takanas")]
current = additions + dover + takanas
def formats(b):
    return "".join(
        f'<a href="{esc(b[k])}" target="_blank" rel="noopener noreferrer">{k.capitalize()} · ${esc(b[k+"Price"])}</a>'
        for k in ("paperback", "hardcover")
    )
def front_button(b):
    image = "editions/" + b["front"]
    label = esc(b["title"] + " · " + b["subtitle"])
    return f'<button type="button" class="dover-cover zoom" data-img="{image}" data-label="{label}" aria-label="Enlarge {label} cover"><img src="{image}" width="700" height="1000" loading="lazy" decoding="async" alt="{label} front cover"></button>'
def card(b):
    name = b["slug"]
    page_info = (f'Sample from the {b["pageCount"]}-page interior' if name.startswith("dover-tzedek") else f'{b["pageCount"]} pages · Hebrew–English')
    front = front_button(b)
    back = (f'<button class="zoom" type="button" data-img="editions/{b["back"]}" data-label="{esc(b["title"])} · Back cover">View back cover</button>' if b.get("back") else "")
    desc = f'<p>{esc(b["description"])}</p>' if b.get("description") else ""
    return f'''<article class="dover-volume" id="{name}">{front}<div class="dover-volume-copy">
<div class="eyebrow">{page_info}</div><h3>{esc(b["title"])}</h3><p class="dover-scope">{esc(b["scope"])}</p>{desc}
<div class="dover-format-links">{formats(b)}</div><a class="dover-sample-link" href="editions/sample.html?book={name}">Read 20-page sample →</a>
<div class="dover-volume-extras"><a href="editions/{b["pdf"]}" download>Download sample PDF ↓</a>{back}</div></div></article>'''
def shelf_card(b):
    title = esc(b["title"]); sub = esc(b["subtitle"]); slug = b["slug"]
    return f'<article class="shelf-book"><a class="shelf-cover" href="#{slug}" aria-label="{title} · {sub}"><img src="editions/{b["front"]}" width="700" height="1000" alt="{title} · {sub}" loading="lazy"></a><a class="shelf-name" href="#{slug}">{title}<br>{sub}</a></article>'
def reader_card(b):
    slug = b["slug"]
    return f'''<section class="shop-group shop-new" data-edition="{slug}"><h3>{esc(b["title"])}</h3><div class="shop-book"><img loading="lazy" decoding="async" src="../editions/{b["front"]}" alt="{esc(b["title"])} · {esc(b["subtitle"])}"><div><div class="book-name">{esc(b["scope"])}</div><div class="formats">{formats(b)}<a class="sample-link" href="editions/sample.html?book={slug}">Read 20-page sample →</a><a href="../editions/{b["pdf"]}" download>Download sample PDF ↓</a></div></div></div></section>'''
def section(id_, heading, lead, records):
    return f'<section class="print-refresh" id="{id_}" aria-labelledby="{id_}-title"><div class="wrap"><div class="section-intro"><h2 id="{id_}-title">{heading}</h2><p>{lead}</p></div><div class="dover-volume-grid">' + "\n".join(map(card,records)) + '</div></div></section>'
def replace_card(page,b):
    pattern=r'<article class="dover-volume" id="'+b["slug"]+r'">.*?</article>'
    match=re.search(pattern,page,re.S)
    assert match,b["slug"]
    if not b.get("description"):
        desc=re.search(r'</h3><p class="dover-scope">.*?</p><p>(.*?)</p>',match[0],re.S)
        if desc:b=dict(b,description=html.unescape(desc[1]))
    return page[:match.start()]+card(b)+page[match.end():]

home_path=ROOT/"index.html"
page=home_path.read_text()
# Rebuild this block on repeat runs, including after the older shelf updater.
page=re.sub(r'<!-- kdp-releases:start -->.*?<!-- kdp-releases:end -->\s*','',page,flags=re.S)
page=page.replace('id="new-books" aria-labelledby="new-books-title"','id="pri-tzaddik-months-shabbos" aria-labelledby="months-shabbos-title"').replace('id="new-books-title"','id="months-shabbos-title"')
new=section("new-books","Pri Tzaddik","The three volumes of Sefer Bereishis cover the parshiyos from Bereishis through Vayechi. Daled Parshiyos and Purim follows the readings and moadim from Shekalim through HaChodesh.",additions[:4])
anchor='<section class="new-books" id="pri-tzaddik-months-shabbos"'
assert anchor in page
page=page.replace(anchor,'<!-- kdp-releases:start -->'+new+'<!-- kdp-releases:end -->\n'+anchor,1)
page=page.replace('New from Akiva Publishing</div><h2 id="months-shabbos-title">Two new paths into Pri Tzaddik.','Pri Tzaddik</div><h2 id="months-shabbos-title">The months and Shabbos.').replace('Both new editions are now available','Both editions are available').replace('Newly published · Hardcover &amp; paperback','Hardcover &amp; paperback')
release_cover=lambda b, caption: f'<a href="#{b["slug"]}" class="hero-edition"><img src="editions/{b["front"]}" width="700" height="1000" decoding="async" fetchpriority="high" alt="{esc(b["title"]+" · "+b["subtitle"])}"><span>{esc(caption)}</span></a>'
page=re.sub(r'<div class="hero-edition-covers"[^>]*>.*?</div>(?=</div></section>)',lambda _: '<div class="hero-edition-covers" aria-label="New Pri Tzaddik releases">'+release_cover(additions[2],"Bereishis III · Vayeshev–Vayechi")+release_cover(additions[3],"Daled Parshiyos and Purim")+'</div>',page,count=1,flags=re.S)
page=re.sub(r'<a class="hero-release-link" href="#(?:pri-tzaddik-shemos|collection)">.*?</a>','<a class="hero-release-link" href="#collection">Browse all 17 books →</a>',page)
page=re.sub(r'(<a class="hero-release-link" href="#collection">Browse all 17 books →</a>)(?:\1)+', r'\1', page)
page=page.replace('Shemos previews</a>','Sefer Shemos</a>')
for b,old in zip(seasonal,[494,536]):
    pattern=r'(<article class="print-release" id="'+b['slug']+r'".*?</article>)'
    page=re.sub(pattern,lambda m:m[0].replace(str(old)+' pages',str(b["pageCount"])+' pages'),page,flags=re.S)
for b in additions[4:6]+dover+takanas:page=replace_card(page,b)
page=replace_section(page,"resisei",section("resisei","Resisei Layla","Rav Tzadok on Torah and prayer, faith and longing, and the light that can emerge from concealment. Each volume pairs the Hebrew with an English translation and annotated sources.",additions[6:8]))
page=page.replace('resisei-volume-ii-front-original.webp','editions/'+additions[7]["front"]).replace('resisei-volume-i-front-original.webp','editions/'+additions[6]["front"])
for vol,b in zip(['i','ii'],additions[6:8]):
    page=page.replace('resisei-volume-'+vol+'-actual-page.webp','editions/'+b['pageDirectory']+'/page-04.webp')
for slug,booktitle in [('dover-tzedek','Dover Tzedek'),('tzidkas-hatzaddik','Tzidkas HaTzaddik')]:
    page=re.sub(r'<button class="dover-scene zoom"[^>]*data-img="editions/'+slug+r'-(?:two-volumes-shtenders|pair)\.webp".*?</button>',f'<button class="dover-scene zoom" type="button" data-img="editions/{slug}-pair.webp" data-label="{booktitle} · Volumes I and II" aria-label="Enlarge both {booktitle} covers"><img src="editions/{slug}-pair.webp" width="1200" height="720" loading="lazy" alt="{booktitle}, Volumes I and II"></button>',page,flags=re.S)
# The collection includes five previously published titles outside the KDP screenshots.
shelf=current[:4]+[b for b in (load("print-refresh")) if "shemos" in b["slug"]]+seasonal+additions[4:6]+takanas+additions[6:8]+dover
livy='<article class="shelf-book"><a href="#livyasan" class="shelf-cover"><img src="livyasan-cover.jpg" width="700" height="1000" loading="lazy" alt="The Livyasan and Shavuos"></a><a class="shelf-name" href="#livyasan">The Livyasan and Shavuos</a></article>'
collection='<section class="collection collection-current" id="collection" aria-labelledby="collection-title"><div class="wrap collection-copy"><div class="eyebrow">Akiva Publishing</div><h2 id="collection-title">The bookshelf</h2><p>Explore all 17 printed sefarim. Select a cover for its sample and ordering information.</p></div><div class="wrap"><button class="zoom collection-photo" type="button" data-img="editions/akiva-bookshelf.webp" data-label="The Akiva Publishing bookshelf" aria-label="Enlarge the seventeen-volume bookshelf"><img src="editions/akiva-bookshelf.webp" width="2040" height="860" alt="All seventeen Akiva Publishing volumes on two walnut shelves" loading="lazy"></button><div class="catalog-shelf" aria-label="The complete print collection">'+''.join(map(shelf_card,shelf))+livy+'</div></div></section>'
page=replace_section(page,"collection",collection)
page=page.replace('content="https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/library/icons/icon-512.png"','content="https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/editions/akiva-bookshelf.webp"')
page=page.replace('Volumes I &amp; II · 690 pages combined · Hardcover &amp; paperback','Volumes I &amp; II · Hardcover &amp; paperback')
page=page.replace('front and back covers on a shtender','front and back covers on a walnut shelf').replace('front and back covers displayed on a wooden shtender','front and back covers displayed on a walnut shelf')
home_path.write_text(page)

reader_path=ROOT/"library/index.html"
reader=reader_path.read_text()
reader=re.sub(r'<!-- kdp-reader:start -->.*?<!-- kdp-reader:end -->\s*','',reader,flags=re.S)
start='<!-- akiva-new-book-cards-start -->'
assert start in reader
reader=reader.replace(start,'<!-- kdp-reader:start -->'+'\n'.join(map(reader_card,additions[:4]))+'<!-- kdp-reader:end -->\n'+start,1)
reader=re.sub(r'<p class="shop-intro">.*?</p>','<p class="shop-intro">Browse the printed sefarim, open a sample, or choose a binding on Amazon.</p>',reader,count=1,flags=re.S)
for b in additions[4:6]+dover+takanas:
    reader,n=re.subn(r'<section class="shop-group[^"]*" data-edition="'+b['slug']+r'">.*?</section>',lambda _:reader_card(b),reader,count=1,flags=re.S)
    assert n, b['slug']
rg=r'<section class="shop-group"><h3>Resisei Layla · Two Volumes</h3>.*?</section>'
reader=re.sub(rg,lambda _:'<section class="shop-group"><h3>Resisei Layla · Two Volumes</h3>'+''.join(re.search(r'<div class="shop-book">.*(?=</section>)',reader_card(b),re.S)[0] for b in additions[6:8])+'</section>',reader,flags=re.S)
reader_path.write_text(reader)
swfile=ROOT/"library/sw.js"
sw=swfile.read_text()
if 'storefront-20261201' not in sw:swfile.write_text(re.sub(r'(const SHELL = `[^`]+)(`;)',r'\1-storefront-20261201\2',sw,count=1))
