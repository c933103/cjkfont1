"""Run from this evidence folder with Python 3 and Git. No font or network access."""
import csv, subprocess, tempfile
from pathlib import Path
here = Path(__file__).resolve().parent
base = '7fceab4a590aa0418b83b43884d3a7f31c7f43e2'
def table(p):
    with p.open(encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t'))
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for path in ['work/unicode/registry.py','work/unicode/verify.py','work/unicode/repertoire.py',
                 'work/mappings/unicode/mj.tsv','work/mappings/unicode/README.md']:
        p = root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(subprocess.check_output(['git','show',base+':'+path], cwd=here))
    maps = root / 'work/mappings/unicode'
    original = table(maps/'mj.tsv')
    for patch, count in [('mj-fix',0),('caaph-trial',21),('caaph-regional',46),('stage3',67),('stage4',89)]:
        for opt in (['--check'],[]):
            subprocess.run(['git','apply',*opt,str(here/(patch+'.patch'))],cwd=root,check=True)
        after = table(maps/'mj.tsv')
        assert len(original)==len(after)==2526
        diffs = [(a,b) for a,b in zip(original,after) if a!=b]
        assert len(diffs)==1
        a,b = diffs[0]
        assert (a['donor'],b['base'],b['selector'],b['MJ'],b['donor'])==('E0100','6B21','E0103','MJ014749','E0102')
        rows = [r for f in maps.glob('caaph*.tsv') for r in table(f)]
        assert len(rows)==len({(r['base'],r['selector']) for r in rows})==count
        print(patch, count, 'CAAPH pairs')
    for stage,weights,editions,ivs in [(1,14,112,17421),(2,8,70,17446),(4,14,112,17489)]:
        rows=table(here/f'stage-{stage}.tsv')
        assert len(rows)==len({(r['family'],r['weight']) for r in rows})==weights
        assert sum(int(r['editions']) for r in rows)==editions
        assert all(int(r['IVS'])==ivs and int(r['SVS'])==428 for r in rows)
        assert all(int(r['shaped_pairs'])==int(r['editions'])*(ivs+428)*12 for r in rows)
        print(stage, weights, editions, sum(int(r['shaped_pairs']) for r in rows))

        if stage==4:
            assert sum(int(r['outline_metric_checks']) for r in rows)==10080
            assert sum(int(r['targeted_shapes']) for r in rows)==120960
