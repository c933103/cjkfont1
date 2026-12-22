import ctypes as C, json, pathlib
from fontTools.ttLib import TTFont
lib=C.CDLL('libharfbuzz.so.0');P=C.c_void_p;I=C.c_int;U=C.c_uint;B=C.c_char_p
def f(name,rest,*args):
 x=getattr(lib,name);x.restype=rest;x.argtypes=args;return x
class GI(C.Structure):
 _fields_=[('codepoint',U),('mask',U),('cluster',U),('v1',U),('v2',U)]
blob=f('hb_blob_create_from_file',P,B);face=f('hb_face_create',P,P,U); font=f('hb_font_create',P,P); ot=f('hb_ot_font_set_funcs',None,P)
buf=f('hb_buffer_create',P);add=f('hb_buffer_add_codepoints',None,P,C.POINTER(U),I,U,I);di=f('hb_direction_from_string',I,B,I);sd=f('hb_buffer_set_direction',None,P,I);sc=f('hb_script_from_string',U,B,I);ss=f('hb_buffer_set_script',None,P,U);lang=f('hb_language_from_string',P,B,I);sl=f('hb_buffer_set_language',None,P,P);shape=f('hb_shape',None,P,P,P,U);infos=f('hb_buffer_get_glyph_infos',C.POINTER(GI),P,C.POINTER(U));db=f('hb_buffer_destroy',None,P)
fnts={int(p.stem.split('P')[1].split('-')[0]):(p,TTFont(p)) for p in pathlib.Path('.').glob('*.otf')};runtime={}
for n,(p,t) in fnts.items():
 b=blob(str(p).encode());fc=face(b,0);fn=font(fc);ot(fn);runtime[n]=fn
rows=json.load(open('result.json'))['rows'];tests=[]
for row in rows:
 c=int(row['base'],16);v=int(row['selector'],16);fn=runtime[c>>16]; want=fnts[c>>16][1].getGlyphID(row['name'])
 for d in [b'ltr',b'ttb']:
  b=buf();x=(U*2)(c,v);add(b,x,2,0,2);sd(b,di(d,-1));ss(b,sc(b'Hani',-1));sl(b,lang(b'zh-Hans',-1));shape(fn,b,None,0);count=U();g=infos(b,C.byref(count));got=[g[i].codepoint for i in range(count.value)];db(b);tests.append({'base':row['base'],'selector':row['selector'],'direction':d.decode(),'expected':[want],'actual':got,'match':got==[want]})
version=f('hb_version_string',B)().decode()
out={'harfbuzz':version,'total':len(tests),'matches':sum(x['match'] for x in tests),'mismatches':[x for x in tests if not x['match']],'u732e':[x for x in tests if x['base']=='0x732e']}
pathlib.Path('shaping.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
