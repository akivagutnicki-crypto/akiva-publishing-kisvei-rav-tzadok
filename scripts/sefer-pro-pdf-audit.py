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
outside_trim, tight_inside, top_ink = [], [], []
for index, page in enumerate(node for node in boxes.iter() if node.tag.rsplit('}',1)[-1]=='page'):
    for word in (node for node in page.iter() if node.tag.rsplit('}',1)[-1]=='word'):
        x1,y1,x2,y2 = (float(word.get(key)) for key in ('xMin','yMin','xMax','yMax'))
        if x1<0 or x2>504.1 or y1<0 or y2>720.1: outside_trim.append(index+1)
        if ((index%2==0 and x1<45) or (index%2==1 and x2>459)) and word.text and word.text.strip(): tight_inside.append(index+1)
        if index>=7 and 49<y1<54: top_ink.append(index+1)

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
    'pages_with_body_ink_above_0_75_in_top_margin':sorted(set(top_ink)),
    'qualification':'Text boundaries and word boxes are automated heuristics; visual proof review remains necessary.'}
(root/'pdf-audit.json').write_text(json.dumps(report,indent=2))
print('SEFER_PRO_PDF_AUDIT '+json.dumps(report))
assert report['all_pages_exact_7x10'] and report['annotations']==0 and report['all_fonts_embedded']
assert not report['pages_with_text_outside_trim']
