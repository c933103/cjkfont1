from fontTools.ttLib import TTFont
import subprocess,json
from pathlib import Path
r={}
for p in sorted([*Path(".").glob("private-J8005-*-12.ttf"),*Path(".").glob("private-J8005-*-13.ttf")]):
 q=Path("private-ots-"+p.name.removeprefix("private-"));n=p.name
 x=subprocess.run(['/tmp/cjkfont-wheel1000/site/ots/ots-sanitize',str(p),str(q)],capture_output=True,text=True,check=True)
 f=TTFont(q);assert 'glyf' in f and any(t.format==14 for t in f['cmap'].tables)
 r[n]={'tables':f.keys(),'stderr':x.stderr,'stdout':x.stdout}
Path('ots.json').write_text(json.dumps(r,indent=2)+'\n')
