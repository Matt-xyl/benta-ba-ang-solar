"""Static acceptance for the visual edition. Visual inspection remains separate."""
import argparse,base64,sys
from pathlib import Path
import pymupdf as pdf
from bs4 import BeautifulSoup
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from solar.companion_plates import PLATES, original_svg
from solar.plate_checks import verify_plate

def verify(out):
    doc=pdf.open(out/'Benta-ba-ang-Solar-Research-Brief.pdf')
    assert len(doc)==6
    headings=('Benta ba ang Solar?','The unknown is timing','The missing savings values',
              'The balance carries forward','What was actually checked','How to defend the result')
    page_expect={
        1:['₱2,541.72–₱4,772.58','₱5,500.00','₱3,000.00','₱3,972.25'],
        2:['2,541.72 – 3,972.25','4,635.58','137.00'],
        3:['2,859.68','3,089.36','229.68'],
        4:['41,835.87','60,387.73','28,049.33','47,615.22'],
        5:['90 / 90','68 / 90','158 / 180','0.10'],
        6:['NASA POWER hourly API','ERC Annex A','DOE electricity monitor'],
    }
    for i,page in enumerate(doc,1):
        extracted=page.get_text().replace('\u200b','')
        assert headings[i-1] in extracted, (i,'title')
        for value in page_expect[i]:assert value in extracted,(i,value)
        assert abs(page.rect.width-595.44)<.1 and abs(page.rect.height-841.68)<.1
        assert len(page.get_images())==0,'unexpected flattened image in vector dossier'
        if i in (2,3,4):assert len(page.get_drawings())>=15
        if i==6:assert len(page.get_links())==4
        lines=[]
        for b in page.get_text('dict')['blocks']:
            if 'lines' not in b:continue
            for ln in b['lines']:
                bb=pdf.Rect(ln['bbox']);lines.append(bb)
                assert bb.x0>36 and bb.x1<page.rect.width-38,(i,bb,ln)
                assert bb.y0>20 and bb.y1<page.rect.height-16,(i,bb)
        for n,a in enumerate(lines):
            for b in lines[n+1:]:
                overlap=a&b
                assert overlap.is_empty or overlap.width<2 or overlap.height<2,(i,str(a),str(b),'overlapping text')
        assert '\ufffd' not in extracted
    for name in PLATES:
        f=out/('figure-'+name+'.svg')
        verify_plate(name,f.read_text('utf8'))
    h=BeautifulSoup((out/'Benta-ba-ang-Solar-Technical-Companion.html').read_text('utf8'),'html.parser')
    ids=[e['id'] for e in h.select('[id]')]
    assert len(ids)==len(set(ids)),[n for n in ids if ids.count(n)>1]
    for e in h.select('nav a'):assert e['href'][1:] in ids
    assert len(h.select('img'))==3 and all(a['src'].startswith('data:image/svg+xml;base64,') and a['alt'] for a in h.select('img'))
    for name, img in zip(PLATES, h.select('img'), strict=True):
        embedded=base64.b64decode(img['src'].split(',',1)[1],validate=True)
        assert embedded==original_svg(name), 'embedded historical figure changed: '+name
        verify_plate(name,embedded.decode('utf8'))
    print('PASS six portrait vector pages, original numeric anchors, selected clickable primary links, bounds/overlap scan, three no-raster SVGs, companion navigation and alt text.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('out',type=Path);verify(ap.parse_args().out)
