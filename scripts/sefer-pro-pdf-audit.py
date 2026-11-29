"""Inspect the complete integration-test PDF without logging manuscript text."""
import json
from pathlib import Path
import re
import subprocess
import unicodedata
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from pypdf import PdfReader

root = Path('sefer-pro-benchmark-output')
pdf = root / 'Tzidkas_Volume_I_Sefer_Pro_Comparison.pdf'
reader = PdfReader(pdf)
sizes = sorted({(float(page.mediabox.width),float(page.mediabox.height)) for page in reader.pages})
text = subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True)
fonts = subprocess.check_output(['pdffonts',str(pdf)],text=True)
rows = [line.split() for line in fonts.splitlines()[2:] if line.strip()]
boxes = ET.fromstring(subprocess.check_output(['pdftotext','-bbox',str(pdf),'-']))
outside_trim, tight_inside, top_ink, margin_overflow = [], [], [], []
top_words=[]
for index, page in enumerate(node for node in boxes.iter() if node.tag.rsplit('}',1)[-1]=='page'):
    for word in (node for node in page.iter() if node.tag.rsplit('}',1)[-1]=='word'):
        x1,y1,x2,y2 = (float(word.get(key)) for key in ('xMin','yMin','xMax','yMax'))
        if x1<0 or x2>504.1 or y1<0 or y2>720.1: outside_trim.append(index+1)
        if ((index%2==0 and x1<45) or (index%2==1 and x2>459)) and word.text and word.text.strip(): tight_inside.append(index+1)
        if index>=6 and y1<54 and y2>49:
            top_ink.append(index+1)
            top_words.append({'page':index+1,'box':[x1,y1,x2,y2],'text':word.text})
        if index>=6 and (x1<(59.47 if index%2==0 else 36)-1 or x2>(468 if index%2==0 else 444.53)+1): margin_overflow.append(index+1)

def tokens(value):
    value=re.sub(r'(?<=[A-Za-z])[-\u00ad\u2010\u2011]\s*(?=[A-Za-z])','',value)
    return re.findall(r'[a-z]+',unicodedata.normalize('NFKC',value).casefold())

hay=' '+' '.join(tokens(text))+' '
source=Path('sources/akiva/docx/Tzidkas_HaTzaddik_Volume_I_7x10.docx')
namespace='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
missing=[]
with ZipFile(source) as package:
    notes=ET.fromstring(package.read('word/footnotes.xml'))
    positive=[note for note in notes if int(note.get(namespace+'id'))>0]
    for note in positive:
        words=tokens(' '.join(node.text or '' for node in note.iter(namespace+'t')))
        if ' '+' '.join(words[:5])+' ' not in hay or ' '+' '.join(words[-5:])+' ' not in hay:
            missing.append(int(note.get(namespace+'id')))
report={'pages':len(reader.pages),'page_sizes_points':sizes,'all_pages_exact_7x10':sizes==[(504.0,720.0)],
    'annotations':sum(len(page.get('/Annots',[])) for page in reader.pages),
    'all_fonts_embedded':bool(rows) and all(row[-5]=='yes' for row in rows),'font_report':fonts,
    'source_footnotes':len(positive),'note_boundary_matches':len(positive)-len(missing),'unmatched_note_ids':missing,
    'text_characters':len(text),'hebrew_characters':sum('\u0590'<=char<='\u05ff' for char in text),
    'pages_with_text_outside_trim':sorted(set(outside_trim)),
    'pages_with_ink_inside_0_625_in_binding_margin':sorted(set(tight_inside)),
    'pages_with_body_font_boxes_above_0_75_in_top_margin':sorted(set(top_ink)),
    'pages_with_ink_beyond_requested_side_margins':sorted(set(margin_overflow)),
    'qualification':'Text boundaries and word boxes are automated heuristics; visual proof review remains necessary.'}
print('TOP_WORD_BOXES '+json.dumps(top_words[:20]))
assert report['all_pages_exact_7x10'] and report['annotations']==0 and report['all_fonts_embedded']
assert not report['pages_with_text_outside_trim']

# These page images are internal QA evidence, not reader-app screenshots.
import base64
from PIL import Image
ink_pages=[]
for index,number in enumerate(sorted(set(top_ink))):
 target=root/('top-margin-'+str(number))
 subprocess.check_call(['pdftoppm','-f',str(number),'-l',str(number),'-singlefile','-r','288','-x','144','-y','196','-W','1728','-H','64','-png',str(pdf),str(target)])
 with Image.open(target.with_suffix('.png')) as full:
  gray=full.convert('L')
  pixels=gray.load()
  hits=[(x,y) for y in range(20) for x in range(gray.width) if pixels[x,y]<100]
  below=[y for y in range(64) if any(pixels[x,y]<100 for x in range(gray.width))]
  if hits:ink_pages.append(number)
  if index<3 or hits:print('TOP_MARGIN_PIXELS '+json.dumps({'page':number,'dark_pixels_above_54pt':len(hits),'first_ink_y_pt':49+min(below)/4 if below else None}))
  if index<3:print('TOP_MARGIN_IMAGE '+json.dumps({'page':number,'base64':base64.b64encode(target.with_suffix('.png').read_bytes()).decode()}))
 target.with_suffix('.png').unlink()
report['top_margin_raster_checked_pages']=len(set(top_ink))
report['top_margin_raster_dpi']=288
report['pages_with_body_ink_above_0_75_in_top_margin']=ink_pages
(root/'pdf-audit.json').write_text(json.dumps(report,indent=2))
print('SEFER_PRO_PDF_AUDIT '+json.dumps(report))
assert not ink_pages, 'Printed Hebrew marks exceed the requested top margin'
assert not report['unmatched_note_ids'] and not report['pages_with_ink_beyond_requested_side_margins']
for number in [7,9,50,200,len(reader.pages)]:
 target=root/('review-page-'+str(number))
 subprocess.check_call(['pdftoppm','-f',str(number),'-l',str(number),'-singlefile','-r','72','-png',str(pdf),str(target)])
 print('RECONCILIATION_QA_IMAGE '+json.dumps({'page':number,'base64':base64.b64encode(target.with_suffix('.png').read_bytes()).decode()}))
chapters={}
for index,page in enumerate(text.split('\f')):
 if index<6:continue
 for line in page.splitlines():
  match=re.fullmatch(r'\s*Siman\s+(\d+)\s*',line)
  if match:chapters.setdefault(int(match[1]),index+1)
print('EXPORTED_CHAPTER_PAGES '+json.dumps(chapters))
reference_chapters=json.loads('{"1":7,"2":8,"3":9,"4":11,"5":12,"6":13,"7":14,"8":16,"9":17,"10":18,"11":18,"12":19,"13":22,"14":23,"15":25,"16":27,"17":28,"18":30,"19":31,"20":32,"21":35,"22":35,"23":36,"24":38,"25":40,"26":41,"27":42,"28":43,"29":44,"30":45,"31":46,"32":47,"33":48,"34":49,"35":50,"36":51,"37":55,"38":56,"39":56,"40":59,"41":62,"42":63,"43":65,"44":66,"45":68,"46":70,"47":72,"48":76,"49":77,"50":79,"51":81,"52":82,"53":84,"54":85,"55":87,"56":89,"57":91,"58":92,"59":94,"60":96,"61":97,"62":99,"63":102,"64":104,"65":106,"66":108,"67":110,"68":111,"69":113,"70":115,"71":117,"72":120,"73":122,"74":125,"75":125,"76":127,"77":129,"78":131,"79":134,"80":136,"81":138,"82":140,"83":142,"84":144,"85":146,"86":148,"87":151,"88":153,"89":154,"90":157,"91":159,"92":162,"93":164,"94":167,"95":168,"96":170,"97":173,"98":176,"99":178,"100":179,"101":182,"102":185,"103":187,"104":191,"105":194,"106":197,"107":200,"108":204,"109":206,"110":209,"111":213,"112":215,"113":216,"114":218,"115":221,"116":224,"117":227,"118":231,"119":233,"120":235,"121":237,"122":239,"123":241,"124":244,"125":247,"126":249,"127":251,"128":253,"129":256,"130":259,"131":261,"132":264,"133":266,"134":268,"135":270,"136":271,"137":274,"138":276,"139":278,"140":280,"141":283,"142":285,"143":287,"144":289,"145":292,"146":294,"147":297,"148":301,"149":303,"150":306,"151":309,"152":310,"153":313,"154":315,"155":318,"156":321,"157":323,"158":328,"159":331,"160":333,"161":335,"162":337,"163":340,"164":344,"165":347,"166":349,"167":351,"168":354,"169":356,"170":358}')
print('CHAPTER_MATCH_COUNTS '+json.dumps({'chapters':len(chapters),'same_physical_page_as_libreoffice':sum(reference_chapters.get(str(n))==p for n,p in chapters.items()),'different':[{ 'siman':n,'sefer_pro':p,'libreoffice':reference_chapters.get(str(n))} for n,p in chapters.items() if reference_chapters.get(str(n))!=p]}))
