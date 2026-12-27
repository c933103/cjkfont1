"""Check complete release inventory (style/weight/format-neutral; no style allowlist).

Independent planned inventory JSON: {"instances": [rows with all dimensions and layout_capable]}
Produced inventory JSON: {"instances": [{"style": ..., "region": ..., "weight_or_axis": ...,
 ... each other policy dimension..., "layout_capable": true, "outputs": {
 "conventional": {"files": [...], "verified": true},
 "marked-default": {"files": [...], "verified": true}}}]}
Paths are relative to release root. A native, non-shaping export must identify
its paired OpenType instance by all dimensions except format; the two layout
capable outputs must independently pass. This checks scope/structure, not
substitution correctness; run actual per-face/axis layout verification first.
"""
import argparse,json
from pathlib import Path

REGIONS={'HK','MO','TC','SC'}
DIMS=('style','region','weight_or_axis','design_or_strike','historical_or_language_variant','compatibility_profile','format','subset_or_repertoire')
MODES=('conventional','marked-default')

def key(row):
    return tuple(row[d] for d in DIMS)

def validate(data,root,planned):
    rows=data['instances'];assert rows,'empty release inventory'
    seen=set();errors=[]
    for row in rows:
        k=key(row)
        if k in seen:errors.append(f'duplicate instance: {k}')
        seen.add(k)
        if not isinstance(row['layout_capable'],bool):errors.append(f'invalid layout capability: {k}');continue
        if not row['layout_capable']:continue
        out=row.get('outputs',{});eligible=row['region'] in REGIONS
        for mode in set(MODES if eligible else ('conventional',)):
            candidate=out.get(mode,{})
            files=candidate.get('files',[])
            if candidate.get('verified') is not True or not files or not all((root/f).is_file() for f in files):
                errors.append(f'missing or unverified {mode}: {k}')
        if eligible and set(out.get('conventional',{}).get('files',[])) & set(out.get('marked-default',{}).get('files',[])):
            errors.append(f'variants reuse same package: {k}')
        if not eligible and 'marked-default' in out:errors.append(f'noneligible marked-default: {k}')
    expected={}
    for row in planned['instances']:
        k=key(row)
        if k in expected:errors.append(f'duplicate planned instance: {k}')
        expected[k]=row['layout_capable']
    if not expected:errors.append('empty planned inventory')
    actual={key(r):r['layout_capable'] for r in rows}
    for k in expected.keys()-actual.keys():errors.append(f'planned instance omitted: {k}')
    for k in actual.keys()-expected.keys():errors.append(f'unplanned instance: {k}')
    for k in expected.keys() & actual.keys():
        if expected[k] is not actual[k]:errors.append(f'layout capability changed: {k}')
    for row in rows:
        if row['region'] not in REGIONS or row['layout_capable']:continue
        if not any(r['layout_capable'] and all(row[d]==r[d] for d in DIMS if d!='format') for r in rows):
            errors.append(f'non-shaping export has no matching layout-capable companion: {key(row)}')
    return errors

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('inventory',type=Path);p.add_argument('root',type=Path);p.add_argument('--planned',required=True,type=Path,help='independent build plan, generated before builds');a=p.parse_args();errors=validate(json.loads(a.inventory.read_text()),a.root,json.loads(a.planned.read_text()))
    if errors:raise SystemExit('\n'.join(errors))
    print('PASS: both verified variants cover every eligible release instance')

if __name__=='__main__':main()
