"""Verify exported OpenType marks. Supports uharfbuzz, with a local ctypes fallback."""
from pathlib import Path
import argparse
from fontTools.ttLib import TTFont, TTCollection
from name_title_marks import BASES, REGIONS, SEQUENCES
try:
    import uharfbuzz as hb
except ImportError:
    hb=None

if hb is None:
    import ctypes as C
    from ctypes.util import find_library
    H=C.CDLL(find_library('harfbuzz'))
    P=C.c_void_p;U=C.c_uint;I=C.c_int
    def bind(n,r,a):
        f=getattr(H,n);f.restype=r;f.argtypes=a;return f
    class Info(C.Structure):_fields_=[('gid',U),('mask',U),('cluster',U),('v1',U),('v2',U)]
    class Pos(C.Structure):_fields_=[('x',I),('y',I),('ox',I),('oy',I),('v',U)]
    blob=bind('hb_blob_create_from_file',P,[C.c_char_p]);face=bind('hb_face_create',P,[P,U]);font=bind('hb_font_create',P,[P]);funcs=bind('hb_ot_font_set_funcs',None,[P]);buffer=bind('hb_buffer_create',P,[]);add=bind('hb_buffer_add_utf8',None,[P,C.c_char_p,I,U,I]);guess=bind('hb_buffer_guess_segment_properties',None,[P]);setdir=bind('hb_buffer_set_direction',None,[P,I]);shape=bind('hb_shape',None,[P,P,P,U]);infos=bind('hb_buffer_get_glyph_infos',C.POINTER(Info),[P,C.POINTER(U)]);positions=bind('hb_buffer_get_glyph_positions',C.POINTER(Pos),[P,C.POINTER(U)]);extents=bind('hb_font_get_glyph_extents',C.c_int,[P,U,C.POINTER(I)])
    bdestroy=bind('hb_buffer_destroy',None,[P]);fdestroy=bind('hb_font_destroy',None,[P]);facedestroy=bind('hb_face_destroy',None,[P]);blobdestroy=bind('hb_blob_destroy',None,[P])

class Shaper:
    def __init__(self,p,index):
        if hb:
            self.font=hb.Font(hb.Face(Path(p).read_bytes(),index));hb.ot_font_set_funcs(self.font)
        else:
            self.blob=blob(str(p).encode());self.face=face(self.blob,index);self.font=font(self.face);funcs(self.font)
    def close(self):
        if not hb:fdestroy(self.font);facedestroy(self.face);blobdestroy(self.blob)
    def shape(self,s,v):
        if hb:
            b=hb.Buffer();b.add_str(s);b.guess_segment_properties();b.direction='ttb' if v else 'ltr';hb.shape(self.font,b)
            return [(i.codepoint,p.x_advance,p.y_advance,p.x_offset,p.y_offset) for i,p in zip(b.glyph_infos,b.glyph_positions)]
        b=buffer();raw=s.encode();add(b,raw,len(raw),0,len(raw));guess(b);setdir(b,6 if v else 4);shape(self.font,b,None,0);n=U();ii=infos(b,C.byref(n));pp=positions(b,None);r=[(ii[k].gid,pp[k].x,pp[k].y,pp[k].ox,pp[k].oy) for k in range(n.value)];bdestroy(b);return r
    def ink(self,gid):
        if hb:
            e=self.font.get_glyph_extents(gid);return bool(e and e.width and e.height)
        a=(I*4)();return bool(extents(self.font,gid,a) and a[2] and a[3])


def pairs(f):
    return {(c,v):n for t in f['cmap'].tables if t.format==14 for v,rs in t.uvsDict.items() for c,n in rs}

def check_face(source,si,output,oi,marked):
    a=TTFont(source,fontNumber=si,lazy=True);b=TTFont(output,fontNumber=oi,lazy=True)
    am,bm=a.getBestCmap(),b.getBestCmap();ap,bp=pairs(a),pairs(b)
    assert am.keys()==bm.keys() and all(am[c]==bm[c] for c in am if not marked or c not in BASES)
    assert set(bp)-set(ap)==SEQUENCES and all(bp[k]==v for k,v in ap.items())
    assert b['maxp'].numGlyphs-a['maxp'].numGlyphs==40
    assert b.getGlyphOrder()[:len(a.getGlyphOrder())]==a.getGlyphOrder()
    old,new=Shaper(source,si),Shaper(output,oi);count=0
    try:
        for v in (False,True):
            em=a['head'].unitsPerEm
            def measure(s):
                nonlocal count
                count+=1;r=new.shape(s,v);return sum(-y if v else x for _,x,y,_,_ in r),sum(new.ink(g) and x==y==0 for g,x,y,_,_ in r)
            for s in ('甲乙丙','香港','史記'):
                assert old.shape(s,v)==new.shape(s,v),(s,v)
            for s,original in [('《\ufe01甲乙》\ufe01','《甲乙》'),('〈\ufe01甲乙〉\ufe01','〈甲乙〉'),('＿\ufe02甲乙＿\ufe02','＿甲乙＿')]:
                assert old.shape(original,v)==new.shape(s,v),(s,v,old.shape(original,v),new.shape(s,v))
            for op,cl in [('《\ufe00','》\ufe00'),('〈\ufe00','〉\ufe00'),('＿\ufe00','＿\ufe01')]:
                for n in (1,2,8191,8192,8193):
                    assert measure(op+'甲'*n+cl)==(n*em,n),(op,n,v)
                assert measure(op+'甲乙')==(3*em,0)
                assert measure(op+'甲'+cl+op+'乙'+cl)==(2*em,2)
            assert measure('《\ufe00甲〈\ufe00乙〉\ufe00丙》\ufe00')==(3*em,4)
            assert measure('《\ufe00甲＿\ufe00乙＿\ufe01丙》\ufe00')==(3*em,4)
            for s in ('《甲乙》','＿甲乙＿','〈甲乙〉'):
                assert measure(s)==((2*em,2) if marked else (4*em,0)),(s,v,marked)
            if marked:
                assert measure('＿甲＿乙＿丙＿')==(3*em,2)
                assert measure('＿甲乙')==(3*em,0)
            # Existing Han variation sequences must select the same glyph and
            # metrics in ordinary text. Sample all selectors on a Han base.
            for (c,vs) in list(ap)[:32]:
                s=chr(c)+chr(vs)
                assert old.shape(s,v)==new.shape(s,v),(hex(c),hex(vs),v)
        return count
    finally:
        old.close();new.close();a.close();b.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('output');p.add_argument('--source-face',type=int,default=0);p.add_argument('--output-face',type=int,default=0);p.add_argument('--marked-default',action='store_true');a=p.parse_args()
    print('PASS',check_face(a.source,a.source_face,a.output,a.output_face,a.marked_default),'shape/metric checks')
