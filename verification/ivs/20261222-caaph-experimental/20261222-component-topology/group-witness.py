from pathlib import Path
import os,json,subprocess,struct,hashlib,sys
from fontTools.ttLib import TTFont
p=Path(sys.argv[1]);out=Path(sys.argv[2]);engine=(p/'strokes-oblique.cjs').read_text();engine=engine.replace('for(let i=0;i<drawers.length;i++){font.kWidth=caps[i];drawers[i](paths);}', 'for(let i=0;i<drawers.length;i++){font.kWidth=caps[i];const before=paths.array.length;drawers[i](paths);console.error(JSON.stringify({stroke:i,contours:[before,paths.array.length],cap:caps[i],segments:strokes[i].getControlSegments()}));}')
engine=engine.replace('for (const stroke of font.getDrawers(strokes)) stroke(paths);', 'const dd=font.getDrawers(strokes);for(let i=0;i<dd.length;i++){const before=paths.array.length;dd[i](paths);console.error(JSON.stringify({stroke:i,contours:[before,paths.array.length],cap:width,segments:strokes[i].getControlSegments()}));}');assert 'const before=paths.array.length' in engine
(out/'group-engine.cjs').write_text(engine)
cal=json.load(open(p/'calibration.json'));choices=json.load(open(p/'constrained-style.json')); geom=json.load(open(p/'phase-selected.json'));key='7686 E0102';root=json.load(open(p/'root-map.json'))[key];idx=next(i for i,r in enumerate(geom) if r['key']==key)
for w in (100,300,350,400,500,700,900):
 row=next(x for x in cal if x['family']=='Sans' and x['weight']==w); wi=[100,300,350,400,500,700,900].index(w);option=next(x for x in choices['Sans']['rows'] if x['key']==key)['path'][wi];data=row['candidates'][option];opt={root['source']:{'scale':data['scale'],'densityPenalty':data['densityPenalty'],'clearance':0 if w<=400 else 5.4 if w==500 else 9,'shift':0,'oblique':0}}
 env=os.environ.copy();env['NODE_PATH']='/tmp/cjkfont-caaph-v4-review1135/tree/work/glyphs/extended/node_modules';env['CAAPH_OVERRIDES']=json.dumps(opt)
 cmd=['node',str(out/'group-engine.cjs'),'Sans',str(w)];r=subprocess.run(cmd,input=(root['id']+'\n').encode()+(p/'strokes.tsv').read_bytes(),env=env,capture_output=True,check=True);n=struct.unpack_from('>I',r.stdout)[0];assert n==len(r.stdout)-4
 prior=json.load(open(p/'combined-verification.json'));exp=next(v for v in prior if v['weight']==w)['outlines'][key]['hash'];assert hashlib.sha256(r.stdout[4:]).hexdigest()==exp,(w,exp,hashlib.sha256(r.stdout[4:]).hexdigest())
 info=[json.loads(l) for l in r.stderr.decode().splitlines()];(out/f'group-witness-{w}.json').write_text(json.dumps({'weight':w,'exactOutlineHash':exp,'strokes':info},indent=2)+'\n');print(w,info)
