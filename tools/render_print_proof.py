"""Render border-to-border A4 page PNGs to an explicit local directory for proofing."""
import argparse
from pathlib import Path
import pymupdf as pdf

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pdf',type=Path);p.add_argument('out',type=Path);p.add_argument('--dpi',type=int,default=96);a=p.parse_args()
    if not 48<=a.dpi<=240:p.error('choose proof density between 48 and 240 DPI')
    a.out.mkdir(parents=True,exist_ok=True)
    with pdf.open(a.pdf) as d:
        for i,page in enumerate(d,1):
            x=page.get_pixmap(dpi=a.dpi,alpha=False);x.save(a.out/f'proof-{i:02d}.png')
            print(f'{i:02d} {x.width}x{x.height}, {len(page.get_drawings())} vectors, {len(page.get_images())} raster objects')
if __name__=='__main__':main()
