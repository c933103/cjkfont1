import copy, json, pathlib, tempfile, importlib.util
from hashlib import sha256
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTCollection,TTFont,newTable
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from build_collections import build
from name_title_marks import rename
from check_name_title_mark_release import validate
spec=importlib.util.spec_from_file_location('bind',pathlib.Path(__file__).with_name('verify-release-faces.py'))
bind=importlib.util.module_from_spec(spec);spec.loader.exec_module(bind)
def fixture(style,region,width=700):
    cps=sorted(set(map(ord,'＿《》〈〉甲乙丙香港史記')))
    names={c:f'u{c:X}' for c in cps};order=['.notdef']+list(names.values())+['alternate']
    fb=FontBuilder(1000,isTTF=True);fb.setupGlyphOrder(order);fb.setupCharacterMap(names)
    glyphs={}
    for n in order:
        pen=TTGlyphPen(None);height=500 if n=='alternate' else 700
        pen.moveTo((100,0));pen.lineTo((width,0));pen.lineTo((width,height));pen.lineTo((100,height));pen.closePath();glyphs[n]=pen.glyph()
    fb.setupGlyf(glyphs);fb.setupHorizontalMetrics({n:(1000,100) for n in order});fb.setupHorizontalHeader(ascent=880,descent=-120)
    fb.setupVerticalMetrics({n:(1000,90) for n in order});fb.setupVerticalHeader(ascent=500,descent=-500)
    fb.setupNameTable({'familyName':f'Fixture {style} {region}','styleName':'Regular','psName':f'Fixture-{style}-{region}-Regular'})
    fb.setupOS2();fb.setupPost(keepGlyphNames=True);fb.setupMaxp()
    uv=CmapSubtable.newSubtable(14);uv.platformID,uv.platEncID,uv.language=0,5,255;uv.cmap={};uv.uvsDict={0xE0100:[(ord('甲'),'alternate')]};fb.font['cmap'].tables.append(uv)
    return fb.font

def descriptor(root,file,face):
    p=root/file
    with TTFont(p,fontNumber=face,lazy=True) as f:
        return {'file':file,'face':face,'sha256':sha256(p.read_bytes()).hexdigest(),'postscript':f['name'].getDebugName(6)}

results=[]
with tempfile.TemporaryDirectory() as temp:
    root=pathlib.Path(temp);src=root/'source';out=root/'output';src.mkdir();out.mkdir()
    f=TTCollection();f.fonts=[fixture('RegularKai','HK',720),fixture('Unlisted','HK',680),fixture('Other','JP',660)]
    f.save(src/'fixture.ttc');f.close()
    build(src/'fixture.ttc',out)
    common={'weight_or_axis':'Regular','design_or_strike':'static','historical_or_language_variant':'default','compatibility_profile':'standard','format':'TTC','subset_or_repertoire':'full','layout_capable':True}
    plan={'instances':[]};data={'instances':[]}
    for i,(style,reg) in enumerate([('RegularKai','HK'),('Unlisted','HK'),('Other','JP')]):
        row={**common,'style':style,'region':reg}
        plan['instances'].append({**row,'source_faces':[{**descriptor(src,'fixture.ttc',i),'role':'active' if reg=='HK' else 'excluded'}]})
        marks={'conventional':('conventional/fixture.ttc',i)}
        if reg=='HK':marks['marked-default']=('name-title-mark/fixture-NameAndTitleMark.ttc',i)
        data['instances'].append({**row,'outputs':{mode:{'files':[file],'verified':True,'faces':[{**descriptor(out,file,j),'source_index':0}]} for mode,(file,j) in marks.items()}})
    def run(name,mut=None,expected=True):
        d,p=copy.deepcopy(data),copy.deepcopy(plan)
        if mut:mut(d,p)
        old=validate(d,out,p)
        errors,receipts=bind.validate_faces(d,out,p,src)
        result={'case':name,'old_scope_pass':not old,'native_pass':not errors,'errors':errors,'receipts':receipts}
        results.append(result);print(name,'old',not old,'native',not errors,'checks',sum(x['checks'] for x in receipts),flush=True)
        assert (not errors)==expected,(name,errors)
    run('shared TTC, separate faces accepted')
    run('wrong conventional face index',lambda d,p:d['instances'][1]['outputs']['conventional']['faces'][0].update(descriptor(out,'conventional/fixture.ttc',0)),False)
    run('wrong marked face despite genuine package',lambda d,p:d['instances'][1]['outputs']['marked-default']['faces'][0].update(descriptor(out,'name-title-mark/fixture-NameAndTitleMark.ttc',0)),False)
    run('claimed verification on placeholder',lambda d,p:( (out/'placeholder.txt').write_text('not a font'),d['instances'][0]['outputs']['conventional'].update(files=['placeholder.txt'],faces=[{'file':'placeholder.txt','face':0,'sha256':sha256(b'not a font').hexdigest(),'postscript':'Fixture-RegularKai-HK-Regular','source_index':0}])),False)
    run('changed bytes digest rejected',lambda d,p:d['instances'][0]['outputs']['conventional']['faces'][0].update(sha256='0'*64),False)
    run('source face not independently planned',lambda d,p:p['instances'][0].pop('source_faces'),False)
    run('two distinct styles same source face',lambda d,p:(p['instances'][1].update(source_faces=copy.deepcopy(p['instances'][0]['source_faces'])),d['instances'][1].update(outputs=copy.deepcopy(d['instances'][0]['outputs']))),False)
    (out/'marked-fake.ttc').write_bytes((out/'name-title-mark/fixture-NameAndTitleMark.ttc').read_bytes())
    run('marked font assigned conventional mode',lambda d,p:d['instances'][0]['outputs']['conventional'].update(files=['marked-fake.ttc'],faces=[{**descriptor(out,'name-title-mark/fixture-NameAndTitleMark.ttc',0),'file':'marked-fake.ttc','source_index':0}]),False)
    # Genuine conventional-layout face renamed to masquerade as marked-default.
    with TTCollection(out/'conventional/fixture.ttc',lazy=False) as tc:
        rename(tc.fonts[0]); tc.fonts=tc.fonts[:1];tc.save(out/'wrong-default.ttc')
    run('correct names and hashes but wrong default behavior',lambda d,p:d['instances'][0]['outputs']['marked-default'].update(files=['wrong-default.ttc'],faces=[{**descriptor(out,'wrong-default.ttc',0),'source_index':0}]),False)
    # Extra hidden face in a shared marked package. The two declared faces are
    # genuine and pass actual shaping; the unplanned JP face must still fail.
    with TTCollection(out/'name-title-mark/fixture-NameAndTitleMark.ttc',lazy=False) as tc:
        tc.fonts.append(fixture('Hidden','JP',670));tc.save(out/'extra-face.ttc')
    def extra(d,p):
        for i in (0,1):
            d['instances'][i]['outputs']['marked-default'].update(files=['extra-face.ttc'],faces=[{**descriptor(out,'extra-face.ttc',i),'source_index':0}])
    run('hidden noneligible face in otherwise valid marked TTC',extra,False)
    with TTCollection(src/'fixture.ttc',lazy=False) as tc:
        from fontTools.ttLib.tables._f_v_a_r import Axis
        a=Axis();a.axisTag='wght';a.minValue=100;a.defaultValue=400;a.maxValue=900;a.flags=0;a.axisNameID=2
        tab=newTable('fvar');tab.axes=[a];tab.instances=[];tc.fonts[0]['fvar']=tab;tc.save(src/'variable-source.ttc')
    run('variable source axis not falsely qualified',lambda d,p:p['instances'][0].update(source_faces=[{**descriptor(src,'variable-source.ttc',0),'role':'active'}]),False)
pathlib.Path('results.json').write_text(json.dumps(results,indent=2)+'\n')
