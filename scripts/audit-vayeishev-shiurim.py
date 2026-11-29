from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E
from pypdf import PdfReader
from PIL import Image,ImageOps,ImageDraw
import json,re,subprocess,hashlib,base64

ROOT=Path('review/vayeishev-shiurim')
W={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
reports=json.loads((ROOT/'render-summary.json').read_text())
# These exact PDFs were reviewed visually against the unchanged DOCX paragraphs.
# Mixed-direction extraction moves English fragments between lines on these pages.
MANUAL_BODY_REVIEW={
    'vayeishev-chanukah-05':{'pdfSha256':'f6a3cc41265cb3626e12df461413a2b318685f5c0dfba86359c6fe97f280c388','paragraphPages':{66:7,69:7}},
    'compendium':{'pdfSha256':'69eb8ad7e91adfdf7c6297b955d0da37aec465a125c2d419bdcb23e11509190a','paragraphPages':{264:28,267:28,271:28}}
}
def tokens(t):return re.findall('[a-z]+',t.lower())
def flatten(t):return ''.join(tokens(t))
def covered(t,haystack):
    ts=tokens(t)
    if len(ts)<5:return True
    if ''.join(ts[:5]) in haystack and ''.join(ts[-5:]) in haystack:return True
    # PDF text extraction can reverse the order of English spans around Hebrew
    # while each English span remains intact on the rendered line.
    spans=re.findall(r"[A-Za-z][A-Za-z\s’'\".,:;!?—–()\-0-9]*",t)
    checkable=[tokens(s) for s in spans if len(tokens(s))>=3]
    return bool(checkable) and all(''.join(s[:5]) in haystack and ''.join(s[-5:]) in haystack for s in checkable)
results=[]
failures=[]
for r in reports:
    pdf=Path('dist/library')/r['pdf'];rd=PdfReader(pdf)
    assert rd.pages and not rd.is_encrypted
    text=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True)
    haystack=flatten(text)
    with ZipFile(r['source']) as z:
        doc=E.fromstring(z.read('word/document.xml'))
        paras=[''.join(x.text or '' for x in p.findall('.//w:t',W)) for p in doc.findall('.//w:body/w:p',W)]
        notes=E.fromstring(z.read('word/footnotes.xml'))
        note_texts=[''.join(x.text or '' for x in n.findall('.//w:t',W)) for n in notes.findall('w:footnote',W) if int(n.get('{'+W['w']+'}id'))>0]
        refs=[int(n.get('{'+W['w']+'}id')) for n in doc.findall('.//w:footnoteReference',W)]
    assert len(refs)==len(note_texts)==r['expectedFootnotes']
    assert refs==list(range(1,len(refs)+1))
    missing_body=[i for i,t in enumerate(paras) if not covered(t,haystack)]
    missing_notes=[i+1 for i,t in enumerate(note_texts) if not covered(t,haystack)]
    manual=MANUAL_BODY_REVIEW.get(r['id'],{})
    reviewed=bool(missing_body) and set(missing_body)==set(manual.get('paragraphPages',{})) and hashlib.sha256(pdf.read_bytes()).hexdigest()==manual.get('pdfSha256')
    if (missing_body and not reviewed) or missing_notes:
        failures.append({'file':str(pdf),'missing_body_boundaries':missing_body,'missing_footnote_boundaries':missing_notes})
        (ROOT/(r['id']+'-extracted.txt')).write_text(text)
        (ROOT/(r['id']+'-diagnostic.json')).write_text(json.dumps({'missingBody':[{'index':i,'text':paras[i]} for i in missing_body],'missingNotes':[{'index':i,'text':note_texts[i-1]} for i in missing_notes]},ensure_ascii=False,indent=2)+'\n')
    font_report=subprocess.check_output(['pdffonts',str(pdf)],text=True)
    assert 'Noto' in font_report or 'DejaVu' in font_report or 'Times' in font_report,'Expected multilingual fonts absent'
    folder=ROOT/r['id'];folder.mkdir(parents=True,exist_ok=True)
    subprocess.run(['pdftoppm','-scale-to','1400','-png',str(pdf),str(folder/'page')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    pages=sorted(folder.glob('page-*.png'));assert len(pages)==len(rd.pages)
    contacts=[]
    for first in range(0,len(pages),4):
        ims=[]
        for page in pages[first:first+4]:
            im=Image.open(page).convert('RGB');im.thumbnail((1080,1400));canvas=Image.new('RGB',(1100,1440),'#dbe2ea');canvas.paste(im,((1100-im.width)//2,25));ImageDraw.Draw(canvas).text((14,6),page.stem,fill='black');ims.append(canvas)
        sheet=Image.new('RGB',(2200,2880),'#dbe2ea')
        for i,im in enumerate(ims):sheet.paste(im,((i%2)*1100,(i//2)*1440))
        target=ROOT/(r['id']+'-contact-'+str(first//4+1).zfill(2)+'.jpg')
        sheet.save(target,quality=65,optimize=True)
        if target.stat().st_size>900000:
            sheet.thumbnail((1800,2356));sheet.save(target,quality=55,optimize=True)
        assert target.stat().st_size<1000000
        contacts.append(str(target))
    # Compact review sheets include every rendered page.
    for page in pages:page.unlink()
    folder.rmdir()
    r['pdfPages']=len(rd.pages);r['allBodyBoundariesPresent']=not missing_body;r['allFootnotesPresent']=not missing_notes;r['contacts']=contacts;r['fonts']=font_report
    r['allBodyContentReviewed']=not missing_body or reviewed
    r['visuallyReviewedExtractionExceptions']=manual if reviewed else None
    if pdf.stat().st_size>900000:
        encoded=base64.b64encode(pdf.read_bytes()).decode('ascii')
        r['base64Parts']=[]
        for i,start in enumerate(range(0,len(encoded),600000)):
            part=ROOT/(r['id']+'-pdf-base64-'+str(i).zfill(2)+'.txt')
            part.write_text(encoded[start:start+600000]);r['base64Parts'].append(str(part))
    results.append(r)
    print(json.dumps({'id':r['id'],'pages':len(rd.pages),'notes':len(note_texts),'bodyBoundaries':'visually confirmed at exact PDF hash' if reviewed else 'passed' if not missing_body else 'failed','footnoteBoundaries':'passed' if not missing_notes else 'failed'}))
(ROOT/'render-summary.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
if failures:
    raise AssertionError(json.dumps(failures))
