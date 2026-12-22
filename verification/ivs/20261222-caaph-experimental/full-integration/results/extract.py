import tarfile,io,json,re,hashlib
from pathlib import Path
p=Path(__file__).parent
archive=p/'glyphwiki-dump.tar.gz'
missing=json.load(open(p/'missing.json'))
root_names={k:'u'+k.lower().replace(' ','-u') for k in missing}
def records(member):
    with tarfile.open(archive,'r|gz') as tf:
        for info in tf:
            if info.name==member:
                with tf.extractfile(info) as f:
                    for line in f:
                        a=line.decode('utf-8').strip().split('|')
                        if len(a)==3:
                            n,_,d=map(str.strip,a); n=n.replace(chr(92)+'@','@')
                            if n and d and d[0].isdigit(): yield n,d
                return
def refs(d):
    return [a[7] for s in d.split('$') if (a:=s.split(':'))[0]=='99' and len(a)>7]
allnew=dict(records('dump_newest_only.txt'))
print('newest',len(allnew),'roots',sum(n in allnew for n in root_names.values()),flush=True)
closure={}; pending=set(root_names.values()); versions={}
def close():
    while pending:
        n=pending.pop()
        if n in closure:continue
        if n in allnew or n in versions:
            d=allnew.get(n) or versions[n];closure[n]=d;pending.update(r for r in refs(d) if r not in closure)
        else:
            unresolved.add(n)
unresolved=set();close()
print('first closure',len(closure), 'missing',len(unresolved),sorted(unresolved)[:10],flush=True)
for i in range(5):
    if not unresolved:break
    want=set(unresolved);unresolved.clear()
    versions.update({n:d for n,d in records('dump_all_versions.txt') if n in want})
    pending.update(want);close()
    print('version pass',i,'closure',len(closure),'unresolved',sorted(unresolved)[:20],flush=True)
    if unresolved==want:break
assert not unresolved, sorted(unresolved)
names=sorted(closure)
ids={n:f'g{155856+i:08d}' for i,n in enumerate(names)}
(p/'strokes.tsv').write_text('form\tsource\tstrokes\n'+''.join(f'{ids[n]}\t{n}\t{closure[n]}\n' for n in names))
(p/'root-map.json').write_text(json.dumps({k:{'source':n,'id':ids[n]} for k,n in root_names.items()},indent=2)+'\n')
print('DONE roots',len(root_names),'components',len(closure)-len(root_names),'sha',hashlib.sha256((p/'strokes.tsv').read_bytes()).hexdigest(),flush=True)
