"""Diagnostic, fail-closed per-face binding for the existing release inventory.

Only static delimiter-bearing fonts are qualified by the existing check_face.
Multipart supplemental faces can be checked unchanged, never counted as active.
A real generated independent plan must supply the exact source package and face.
The generic release scope validator remains the first gate.
"""
from pathlib import Path
from hashlib import sha256, file_digest
from fontTools.ttLib import TTFont, TTCollection, TTLibError
from check_name_title_mark_release import validate, key, REGIONS
from name_title_marks import BASES, rename
from verify_marks import check_face, pairs
from build_collections import region

def verified_path(root, descriptor, hashed):
    root=root.resolve()
    p=(root / descriptor['file']).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError('file absent or outside designated root')
    if p not in hashed:
        with p.open('rb') as f: hashed[p]=file_digest(f,'sha256').hexdigest()
    actual=hashed[p]
    if actual!=descriptor['sha256']:
        raise ValueError('package digest mismatch')
    if type(descriptor['face']) is not int or descriptor['face']<0:
        raise ValueError('invalid face index')
    return p

def check_font(p, descriptor, expected_region):
    f=TTFont(p,fontNumber=descriptor['face'],lazy=True,recalcBBoxes=False,recalcTimestamp=False)
    try:
        if 'fvar' in f or 'CFF2' in f:
            raise ValueError('variable-axis substitution acceptance not qualified')
        if region(f)!=expected_region:
            raise ValueError('region mismatch')
        if f['name'].getDebugName(6)!=descriptor['postscript']:
            raise ValueError('PostScript face mismatch')
        return f
    except Exception:
        f.close()
        raise

def unchanged(source, output, marked):
    if marked: rename(source)
    if source.getBestCmap()!=output.getBestCmap() or pairs(source)!=pairs(output):
        raise ValueError('supplemental or excluded face map changed')
    if source['maxp'].numGlyphs!=output['maxp'].numGlyphs:
        raise ValueError('supplemental or excluded glyph count changed')
    for tag in ('GSUB','GPOS','GDEF','CFF ','glyf','hmtx','vmtx','VORG'):
        if tag in source and (tag not in output or source.getTableData(tag)!=output.getTableData(tag)):
            raise ValueError('unchanged face table differs: '+tag)

def validate_faces(data,root,planned,source_root):
    if not __debug__:
        raise RuntimeError('native shaping verifier requires assertions; do not use python -O')
    errors=validate(data,root,planned)
    if errors:return errors,[]
    by_key={key(row):row for row in planned['instances']}
    assigned=set();packages={};hashed={};receipts=[]
    for row in data['instances']:
        if not row['layout_capable']: continue
        k=key(row); plan=by_key[k]
        eligible=row['region'] in REGIONS
        try:
            sources=plan['source_faces']
            if not sources:raise ValueError('no planned font faces')
            # Plan defines role before building and binds to immutable source bytes.
            if len({(s['file'],s['face']) for s in sources})!=len(sources):
                raise ValueError('duplicate planned source face')
            if eligible and not any(s['role']=='active' for s in sources):
                raise ValueError('no active planned eligible face')
            for mode in ('conventional','marked-default') if eligible else ('conventional',):
                declared=row['outputs'][mode]
                actual=declared['faces']
                if len(actual)!=len(sources):
                    raise ValueError('face count mismatch')
                if set(f['file'] for f in actual)!=set(declared['files']):
                    raise ValueError('unbound package in output')
                for d in actual:
                    i=d['source_index']
                    if type(i) is not int or i<0 or i>=len(sources):
                        raise ValueError('invalid planned source index')
                if {d['source_index'] for d in actual}!=set(range(len(sources))):
                    raise ValueError('duplicate or missing source mapping')
                for d in actual:
                    s=sources[d['source_index']]
                    target=verified_path(root,d,hashed); original=verified_path(source_root,s,hashed)
                    # Sharing an actual collection is fine; sharing its same face
                    # across two independent plan entries is not qualified.
                    identity=(d['sha256'],d['face'])
                    if identity in assigned:raise ValueError('duplicate output face attribution')
                    with check_font(original,s,row['region']) as a, check_font(target,d,row['region']) as b:
                        active=eligible and set(BASES)<=set(a.getBestCmap())
                        if active!=(s['role']=='active'):
                            raise ValueError('planned face role mismatches source repertoire')
                        # Derive the target PS name from source; a caller cannot
                        # choose another face and supply its name as a receipt.
                        if mode=='marked-default':
                            rename(a)
                        if a['name'].getDebugName(6)!=b['name'].getDebugName(6):
                            raise ValueError('source/output face identity mismatch')
                        # Reopen for unchanged check, because rename above mutated a.
                    if active:
                        checks=check_face(original,s['face'],target,d['face'],mode=='marked-default')
                        if checks<=0:raise ValueError('no native shaping checks')
                    else:
                        with check_font(original,s,row['region']) as a, check_font(target,d,row['region']) as b:
                            unchanged(a,b,mode=='marked-default')
                        checks=0
                    assigned.add(identity)
                    packages.setdefault(target,set()).add(d['face'])
                    receipts.append({'instance':k,'mode':mode,'source_sha256':s['sha256'],'source_face':s['face'],
                                     'output_sha256':d['sha256'],'output_face':d['face'],'checks':checks})
        except (ValueError,KeyError,IndexError,AssertionError,OSError,TTLibError) as e:
            errors.append(f'{k}: {type(e).__name__}: {e}')
    for package,indices in packages.items():
        with package.open('rb') as f: collection=f.read(4)==b'ttcf'
        if collection:
            with TTCollection(package,lazy=True) as t: count=len(t.fonts)
        else: count=1
        if indices!=set(range(count)):
            errors.append(f'unbound package faces: {package.name}: expected {list(range(count))}, got {sorted(indices)}')
    for path,digest in hashed.items():
        with path.open('rb') as f: current=file_digest(f,'sha256').hexdigest()
        if current!=digest: errors.append(f'package bytes changed during verification: {path.name}')
    return errors,receipts
