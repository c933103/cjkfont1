"""Separate synthetic CFF OpenType/TTC positive, not production CID-CFF."""
import importlib.util, pathlib, tempfile, json
from hashlib import sha256
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTCollection,TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from build_collections import build
spec=importlib.util.spec_from_file_location('b',pathlib.Path(__file__).with_name('verify-release-faces.py'));b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def make(style,reg):
    cps=sorted(set(map(ord,'＿《》〈〉甲乙丙香港史記')));names={c:f'u{c:X}' for c in cps};order=['.notdef']+list(names.values())+['alternate']
    fb=FontBuilder(1000,isTTF=False);fb.setupGlyphOrder(order);fb.setupCharacterMap(names)
    ps=f'Synthetic-{style}-{reg}';fam=f'Synthetic {style} {reg}'
    fb.setupHorizontalMetrics({n:(1000,100) for n in order});fb.setupHorizontalHeader(ascent=880,descent=-120);fb.setupVerticalMetrics({n:(1000,90) for n in order});fb.setupVerticalHeader(ascent=500,descent=-500)
    fb.setupNameTable({'familyName':fam,'styleName':'Regular','psName':ps})
    glyphs={}
    for n in order:
        pen=T2CharStringPen(1000,None);h=500 if n=='alternate' else 700
        pen.moveTo((100,0));pen.lineTo((800,0));pen.lineTo((800,h));pen.lineTo((100,h));pen.closePath()
        glyphs[n]=pen.getCharString()
    fb.setupCFF(ps,{'FullName':fam,'FamilyName':fam,'Weight':'Regular'},glyphs,{})
    fb.setupOS2();fb.setupPost();fb.setupMaxp()
    uv=CmapSubtable.newSubtable(14);uv.platformID,uv.platEncID,uv.language=0,5,255;uv.cmap={};uv.uvsDict={0xE0100:[(ord('甲'),'alternate')]};fb.font['cmap'].tables.append(uv)
    return fb.font
def desc(root,rel,i):
    p=root/rel
    with TTFont(p,fontNumber=i,lazy=True) as f:return {'file':rel,'face':i,'sha256':sha256(p.read_bytes()).hexdigest(),'postscript':f['name'].getDebugName(6)}
with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d);source=root/'source';out=root/'out';source.mkdir();out.mkdir()
    tc=TTCollection();tc.fonts=[make('RegularKai','SC'),make('Other','JP')];tc.save(source/'cff.ttc');tc.close()
    build(source/'cff.ttc',out)
    planned={'instances':[]};data={'instances':[]}
    for i,(style,reg) in enumerate([('RegularKai','SC'),('Other','JP')]):
        row={'style':style,'region':reg,'weight_or_axis':'Regular','design_or_strike':'static','historical_or_language_variant':'default','compatibility_profile':'standard','format':'TTC','subset_or_repertoire':'full','layout_capable':True}
        planned['instances'].append({**row,'source_faces':[{**desc(source,'cff.ttc',i),'role':'active' if reg=='SC' else 'excluded'}]})
        files={'conventional':('conventional/cff.ttc',i)}
        if i==0:files['marked-default']=('name-title-mark/cff-NameAndTitleMark.ttc',0)
        data['instances'].append({**row,'outputs':{m:{'files':[f],'verified':True,'faces':[{**desc(out,f,j),'source_index':0}]} for m,(f,j) in files.items()}})
    errors,receipts=b.validate_faces(data,out,planned,source)
    print('CFF static binding',len(errors),sum(x['checks'] for x in receipts),'checks',flush=True)
    assert not errors,errors
    pathlib.Path('cff-result.json').write_text(json.dumps({'errors':errors,'receipts':receipts},indent=2)+'\n')
