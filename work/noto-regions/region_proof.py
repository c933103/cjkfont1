"""Draw a reproducible sample of additions from the actual regional masters."""

from io import BytesIO
from pathlib import Path
import sys
import uharfbuzz as hb
from fontTools.pens.basePen import BasePen
from reportlab.pdfgen.canvas import Canvas
from artwork import REGIONS, STYLES, mappings


class PDFPen(BasePen):
    def __init__(self, path):
        super().__init__(None)
        self.path = path

    def _moveTo(self, p):
        self.path.moveTo(*p)

    def _lineTo(self, p):
        self.path.lineTo(*p)

    def _curveToOne(self, a, b, c):
        self.path.curveTo(*a, *b, *c)

    def _closePath(self):
        self.path.close()

    def _endPath(self):
        pass


def main(root, out):
    pdf = Canvas(str(out), pagesize=(595, 842), invariant=1)
    pdf.setTitle("CJKFont1 0.103 regional glyph proofs")
    for style in STYLES:
        faces = {
            r: hb.Font(hb.Face((root / ("masters-" + style) / (r + ".ttf")).read_bytes()))
            for r in REGIONS
        }
        rows = [r for r in mappings() if int(r[style], 16)]
        sample = [rows[round(i * (len(rows) - 1) / 29)] for i in range(30)]
        for page in range(2):
            pdf.setFont("Helvetica-Bold", 18)
            pdf.drawString(35, 800, "CJKFont1 0.103 / " + style)
            pdf.setFont("Helvetica", 9)
            pdf.drawString(
                35, 780, "Weight 400. A dash marks an addition unavailable in this regional face."
            )
            for j, r in enumerate(REGIONS):
                pdf.drawCentredString(180 + 83 * j, 751, r)
            for i, row in enumerate(sample[15 * page : 15 * page + 15]):
                cp = int(row["target"], 16)
                y = 701 - 45 * i
                pdf.setFont("Helvetica", 10)
                pdf.drawString(35, y + 8, f"U+{cp:05X}")
                for j, (reg, face) in enumerate(faces.items()):
                    x = 180 + 83 * j
                    face.set_variations({"wght": 400})
                    gid = face.get_nominal_glyph(cp)
                    if not gid:
                        pdf.drawCentredString(x, y + 8, "-")
                        continue
                    pdf.saveState()
                    pdf.translate(x - 17, y)
                    pdf.scale(0.034, 0.034)
                    path = pdf.beginPath()
                    face.draw_glyph_with_pen(gid, PDFPen(path))
                    pdf.drawPath(path, fill=1, stroke=0)
                    pdf.restoreState()
            pdf.showPage()
    pdf.save()


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
