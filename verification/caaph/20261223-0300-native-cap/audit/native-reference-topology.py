"""Extract only aggregate topology from the official CAAPH chart's native 1-bit glyph cells."""
from pathlib import Path
import json,sys,hashlib,collections
from fontTools.ttLib import TTFont
import pathops, fitz, numpy as np
from scipy.ndimage import label,find_objects,generate_binary_structure
p=Path(sys.argv[1]);pdf=Path(sys.argv[2]);ivd=Path(sys.argv[3]);out=Path(__file__).parent
rows=json.load(open(p/'phase-selected.json'));wts=(100,300,350,400,500,700,900)
mapping={a.strip():c.strip() for l in ivd.read_text().splitlines() if '; CAAPH;' in l for a,b,c in [l.split(';')]}
doc=fitz.open(pdf); pages=[(pg,pg.get_text('words'),pg.get_image_info(xrefs=True)) for pg in doc]
fonts={w:TTFont(p/f'combined-Sans-{w}.ttf') for w in wts}
def topology(m,fg_conn,bg_conn):
 fg,n=label(m,structure=generate_binary_structure(2,fg_conn));bg,k=label(~m,structure=generate_binary_structure(2,bg_conn))
 return [n,sum(bool(s[0].start and s[1].start and s[0].stop<m.shape[0] and s[1].stop<m.shape[1]) for s in find_objects(bg))]
result=[]
for i,r in enumerate(rows):
 key=r['key'];ident=mapping[key];selector=key.split()[1]; found=[]
 for pg,ws,ims in pages:
  for a in ws:
   if a[4]!=ident:continue
   for q in ws:
    if q[4]!=selector or abs(q[0]-a[0])>=3 or abs(q[1]-(a[1]-12))>=3:continue
    mid=(q[0]+q[2])/2;y=q[1];clip=fitz.Rect(mid-20,y-30,mid+20,y-1)
    for im in ims:
     bb=fitz.Rect(im['bbox'])
     if clip.contains(bb) and abs((bb.x0+bb.x1)/2-mid)<1:found.append((pg,q,im))
 if len(found)!=1:result.append({'key':key,'label':ident,'status':'ambiguous native image','matches':len(found)});continue
 pg,q,im=found[0]
 assert im['width']==im['height']==128 and im['bpc']==1 and im['xref']>0
 px=fitz.Pixmap(doc,im['xref'])
 arr=np.frombuffer(px.samples,dtype=np.uint8).reshape(px.height,px.width,px.n)
 assert not px.alpha and np.all(arr==arr[:,:,:1])
 assert set(np.unique(arr)).issubset({0,255}),np.unique(arr)
 mask=arr[:,:,0]<128;boundary=bool(mask[0,:].any() or mask[-1,:].any() or mask[:,0].any() or mask[:,-1].any()); padded=np.pad(mask,1)
 tops={'fg4_bg8':topology(padded,1,2),'fg8_bg4':topology(padded,2,1)}
 stable=tops['fg4_bg8']==tops['fg8_bg4'] and not boundary
 row={'key':key,'label':ident,'page':pg.number+1,'imageXref':im['xref'],'imageBox':im['bbox'],'nativeSha256':hashlib.sha256(px.samples).hexdigest(),'referenceTopology':tops,'boundaryInk':boundary,'stable':stable,'vector':{}}
 for w,f in fonts.items():
  name=f.getBestCmap()[0xe000+i];path=pathops.Path();f.getGlyphSet()[name].draw(path.getPen());g=pathops.simplify(path);t=[sum(not c.clockwise for c in g.contours),sum(c.clockwise for c in g.contours)]
  row['vector'][str(w)]={'topology':t,'filledArea':round(g.area,4),'match':stable and t==tops['fg4_bg8']}
 if stable:
  matches=[w for w in wts if row['vector'][str(w)]['match']]
  row['thinMatchHeavyMismatch']=100 in matches and 300 in matches and any(w not in matches for w in (700,900))
  row['allWeightsMatch']=len(matches)==len(wts)
 result.append(row)
good=[r for r in result if r.get('stable')];sus=[r for r in good if r['thinMatchHeavyMismatch']]
summary={'pdfSha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'ivdSha256':hashlib.sha256(ivd.read_bytes()).hexdigest(),'referenceRows':len(result),'uniqueNativeCells':sum('imageXref' in r for r in result),'stableReferenceRows':len(good),'diagonalOrAmbiguous':len(result)-len(good),'matchesByWeight':{w:sum(r['vector'][str(w)]['match'] for r in good) for w in wts},'allWeightsMatch':sum(r['allWeightsMatch'] for r in good),'thinMatchHeavyMismatch':[{k:r[k] for k in ('key','label','referenceTopology','vector')} for r in sus],'caution':'Native chart images are 128x128 one-bit cells. Use agreement under both dual connectivities as a conservative topology screen, not glyph identity or fidelity proof. No glyph image or private font published.'}
(out/'native-topology-audit.json').write_text(json.dumps({'summary':summary,'rows':result},indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='thinMatchHeavyMismatch'},indent=2))
print('Thin match/heavy mismatch:',[(r['key'],r['label'],r['referenceTopology']['fg4_bg8'],[r['vector'][str(w)]['topology'] for w in wts]) for r in sus])
