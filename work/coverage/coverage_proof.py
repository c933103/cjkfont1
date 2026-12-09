"""Portable outlines and magnified native grids for reviewing this release."""
import csv
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.reportLabPen import ReportLabPen
from reportlab.pdfgen import canvas

HERE=Path(__file__).resolve().parent


def specimen(faces, grid_dir, dest):
    pdf=canvas.Canvas(str(dest),pagesize=(612,792),invariant=1,pageCompression=1)
    pdf.setTitle('CJKFont1 glyph proofs')
    def heading(title, description):
        pdf.setFont('Helvetica-Bold',16)
        pdf.drawString(30,750,title)
        pdf.setFont('Helvetica',9)
        pdf.drawString(30,731,description)
    def glyph(font,cp,x,y,size):
        pen=ReportLabPen(font.getGlyphSet(),pdf.beginPath())
        font.getGlyphSet()[font.getBestCmap()[cp]].draw(pen)
        pdf.saveState()
        pdf.translate(x,y)
        pdf.scale(size/1000,size/1000)
        pdf.drawPath(pen.path,fill=1,stroke=0)
        pdf.restoreState()
    def caption(cp,x,y):
        pdf.setFont('Helvetica',7)
        pdf.drawString(x,y,f'U+{cp:04X}')
    for name,file,tsv in [('HK Serif','CJKFont1SerifHK-Regular.otf','hk-serif.tsv'),
                          ('HK Regular Kai','CJKFont1KaiHK-Study.otf','kai-hk.tsv')]:
        with TTFont(faces/file) as f:
            codes=[int(r['target'],16) for r in csv.DictReader((HERE/tsv).open(),delimiter='\t')]
            for offset in range(0,len(codes),80):
                heading(name,f'Component drawings, {offset+1} to {min(offset+80,len(codes))} of {len(codes)}.')
                for i,cp in enumerate(codes[offset:offset+80]):
                    x=30+(i%8)*69
                    y=664-(i//8)*66
                    glyph(f,cp,x,y,44)
                    caption(cp,x,y-12)
                pdf.showPage()
    sizes=(8,10,12)
    grids={n:{ord(g[0]):g.splitlines()[1:] for g in (grid_dir/f'HK-{n}.txt').read_text().strip().split('\n\n')} for n in sizes}
    codes=sorted(grids[8])
    for offset in range(0,len(codes),48):
        heading('HK Pixel at 8, 10 and 12 px','Each group shows the three native designs from left to right at the same enlarged cell pitch.')
        for i,cp in enumerate(codes[offset:offset+48]):
            x=30+(i%4)*139
            y=675-(i//4)*54
            for n in sizes:
                for row,bits in enumerate(grids[n][cp]):
                    for col,bit in enumerate(bits):
                        if bit=='#':
                            pdf.rect(x+col*3,y+(n-1-row)*3,3,3,fill=1,stroke=0)
                x+=n*3+5
            caption(cp,30+(i%4)*139,y-11)
        pdf.showPage()
    pdf.save()
