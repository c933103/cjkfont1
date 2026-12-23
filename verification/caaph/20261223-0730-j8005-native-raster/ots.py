from fontTools.ttLib import TTFont
from pathlib import Path
import subprocess,json
r={}
for k in ('strike','hint'):
 p=Path(f'private-{k}-400.ttf');q=Path(f'private-ots-{k}.ttf')
 a=subprocess.run(['/tmp/cjkfont-wheel1000/site/ots/ots-sanitize',str(p),str(q)],capture_output=True,text=True,check=True)
 f=TTFont(q);r[k]={'inputTables':TTFont(p).keys(),'outputTables':f.keys(),'glyphInstructions':len(f['glyf'][f.getBestCmap()[0xe013]].program.getBytecode()) if hasattr(f['glyf'][f.getBestCmap()[0xe013]],'program') else None,'stdout':a.stdout,'stderr':a.stderr}
Path('ots.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
