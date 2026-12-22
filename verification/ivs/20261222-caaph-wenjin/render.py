import json
from fontTools.ttLib import TTFont
from fontTools.pens.reportLabPen import ReportLabPen
from fontTools.pens.boundsPen import BoundsPen
from reportlab.pdfgen.canvas import Canvas
f=TTFont('WenJinMinchoP0-Regular.otf');gs=f.getGlyphSet();x=json.load(open('result.json'))['selected']
items=[('nominal',x['nominal'])]+[(r['selector'],r['name']) for r in x['explicit']]
c=Canvas('samples.pdf',pagesize=(990,235))
for i,(label,g) in enumerate(items):
 bp=BoundsPen(gs);gs[g].draw(bp);l,b,r,t=bp.bounds
 s=143/max(r-l,t-b); xx=11+i*165+(143-(r-l)*s)/2-l*s; yy=60+(143-(t-b)*s)/2-b*s
 c.saveState(); c.translate(xx,yy);c.scale(s,s); p=c.beginPath(); p.closePath=p.close; pen=ReportLabPen(gs,p); gs[g].draw(pen); c.drawPath(p,stroke=0,fill=1,fillMode=1);c.restoreState();c.setFont('Helvetica',15); c.drawString(13+i*165,31,label)
c.save()
