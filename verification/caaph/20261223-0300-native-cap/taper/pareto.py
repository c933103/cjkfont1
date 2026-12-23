from pathlib import Path
import sys
exec(compile((Path(__file__).parent/'screen.py').read_text().split('baseline={};pool={};stats={}')[0],__file__,'exec'))
baseline={};pool={}
for w in wts:
 f=TTFont(p/f'combined-Sans-{w}.ttf');n=f.getBestCmap()[cp];wit=json.load(open(prev/f'group-witness-{w}.json'));g=union(groups(f,n,wit));r=ras(p/f'combined-Sans-{w}.ttf');b={'cap':None,'area':g.area,'oldArea':g.area,'raster':r,'lost':[],'highMatches':sum(v['top']==[3,3] for k,v in r.items() if k.startswith(('96/','128/')))}
 baseline[w]=b;pool[w]=[b] if w in (100,300) else json.load(open(out/f'candidates-{w}.json'))
def edge(a,b,wa,wb):
 if b['area']<a['area']-.1:return None
 fresh=neg=loss=0
 for k,v in a['raster'].items():
  d=b['raster'][k]['ink']-v['ink'];bd=baseline[wb]['raster'][k]['ink']-baseline[wa]['raster'][k]['ink']
  if d<0:neg+=1;loss-=d;fresh+=int(bd>=0)
 return (fresh,neg,loss)
def node(v):return (len(v['lost']),18-v['highMatches'],abs(v['area']-v['oldArea']))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
for prioritize in ('hard-no-new','min-new','min-loss'):
 def nx(v):
  a=node(v)
  return (0,a[0],0,0,a[1],a[2]) if prioritize!='min-loss' else (a[0],0,0,0,a[1],a[2])
 def ex(a,b,wa,wb):
  e=edge(a,b,wa,wb)
  if e is None or (prioritize=='hard-no-new' and e[0]):return None
  return (e[0],0,e[1],e[2],0,0) if prioritize!='min-loss' else (0,e[0],e[1],e[2],0,0)
 dp=[(nx(v),[i]) for i,v in enumerate(pool[wts[0]])]
 for wa,wb in zip(wts,wts[1:]):
  nd=[]
  for j,b in enumerate(pool[wb]):
   c=[]
   for i,a in enumerate(pool[wa]):
    if dp[i] is None:continue
    e=ex(a,b,wa,wb)
    if e is not None:c.append((add(add(dp[i][0],e),nx(b)),dp[i][1]+[j]))
   nd.append(min(c) if c else None)
  dp=nd
  if not any(dp):print(prioritize,'infeasible at',wb);break
 else:
  score,idx=min(x for x in dp if x is not None)
  sel={w:pool[w][i] for w,i in zip(wts,idx)}
  print(prioritize,score,{w:v['cap'] for w,v in sel.items()})
