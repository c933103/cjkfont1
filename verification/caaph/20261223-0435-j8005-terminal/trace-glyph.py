from pathlib import Path
import os,json,subprocess,hashlib
p=Path('/tmp/cjkfont-caaph-phase2000'); key='555A E0107'; wts=(100,300,350,400,500,700,900)
roots=json.load(open(p/'root-map.json'));cal=json.load(open(p/'calibration.json'));choices=json.load(open(p/'constrained-style.json'));exp={x['weight']:x['outlines'] for x in json.load(open(p/'combined-verification.json'))}
for w in (100,400,700,900):
 row=next(x for x in cal if x['family']=='Sans' and x['weight']==w);idx=next(x['path'][wts.index(w)] for x in choices['Sans']['rows'] if x['key']==key)
 cfg={'scale':row['candidates'][idx]['scale'],'densityPenalty':row['candidates'][idx]['densityPenalty'],'clearance':0,'shift':0,'oblique':0}
 choice=next(x['selected']['choice'] for x in json.load(open(p/'phase-selected.json')) if x['key']==key)
 ob=str(choice).startswith('O');gap,shift=(int(choice[1:]),0) if ob else (map(int,choice.split('-')) if '-' in str(choice) else (int(choice),0))
 if w>400:cfg.update(clearance=gap,shift=shift,oblique=int(ob))
 q=subprocess.run(['node',str(Path(__file__).parent/'inspect.cjs'),'Sans',str(w)],input=(roots[key]['id']+'\n').encode()+(p/'strokes.tsv').read_bytes(),env={**os.environ,'NODE_PATH':'/tmp/cjkfont-caaph-integration1514/tree/work/glyphs/extended/node_modules','CAAPH_OVERRIDES':json.dumps({roots[key]['source']:cfg})},check=True,capture_output=True)
 assert hashlib.sha256(q.stdout[4:]).hexdigest()==exp[w][key]['hash']
 print(w,cfg,q.stderr.decode())
 from fontTools.ttLib import TTFont
 f=TTFont(p/f'combined-Sans-{w}.ttf');n=f.getBestCmap()[int(exp[w][key]['pua'],16)];g=f['glyf'][n];pts=g.coordinates;ends=g.endPtsOfContours
 for i in (5,7,8,12):
  print('points',i,list(pts[0 if i==0 else ends[i-1]+1:ends[i]+1]))
