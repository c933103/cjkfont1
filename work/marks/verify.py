"""Check saved OTFs with system HarfBuzz, using the actual shaped offsets."""
import ctypes as c
import itertools
from pathlib import Path
from fontTools.ttLib import TTFont
from marks import CODES, FIRST, ALLOWED, REGIONS, KEYS, annotate, check_codes

hb = c.CDLL('libharfbuzz.so.0')
ptr, uint, string, integer = c.c_void_p, c.c_uint32, c.c_char_p, c.c_int

def fn(name, result, *args):
    f = getattr(hb, 'hb_' + name)
    f.restype, f.argtypes = result, args
    return f

def shaper(path, lang):
    blob = fn('blob_create_from_file', ptr, string)(str(path).encode())
    face = fn('face_create', ptr, ptr, uint)(blob, 0)
    font = fn('font_create', ptr, ptr)(face)
    fn('ot_font_set_funcs', None, ptr)(font)
    buf = fn('buffer_create', ptr)()
    language = fn('language_from_string', ptr, string, integer)(lang.encode(), -1)
    def shape(text, vertical=False, full=False):
        fn('buffer_reset', None, ptr)(buf)
        fn('buffer_add_utf8', None, ptr,string,integer,uint,integer)(buf,text.encode(),-1,0,-1)
        fn('buffer_set_language', None, ptr,ptr)(buf, language)
        fn('buffer_set_direction', None, ptr,uint)(buf, 6 if vertical else 4)
        if full:
            fn('buffer_set_script', None, ptr,uint)(buf,int.from_bytes(b'Hani','big'))
        fn('buffer_guess_segment_properties', None, ptr)(buf)
        feature = (uint*4)(int.from_bytes(b'ss01','big'),1,0,0xffffffff)
        fn('shape', None, ptr,ptr,ptr,uint)(font,buf,feature,int(full))
        n = uint()
        gid = fn('buffer_get_glyph_infos', c.POINTER(uint), ptr,ptr)(buf,c.byref(n))
        pos = fn('buffer_get_glyph_positions', c.POINTER(integer), ptr,ptr)(buf,c.byref(n))
        return [(gid[i*5], *pos[i*5:i*5+4]) for i in range(n.value)]
    return shape

def variations(t):
    return {(cp,vs):g or t.getBestCmap()[cp] for sub in t['cmap'].tables
            if sub.format == 14 for vs, pairs in sub.uvsDict.items() for cp,g in pairs}

def test(path, source, index, lang):
    src = TTFont(source, fontNumber=index)
    dst = TTFont(path)
    before, after = src.getBestCmap(), dst.getBestCmap()
    assert set(after)-set(before)==set(CODES)
    assert all(after.get(c)==g for c,g in before.items())
    assert variations(src)==variations(dst)
    fn_shape = shaper(path, lang)
    base = len(dst.getGlyphOrder())-2*len(KEYS)
    count = 0
    for vertical,full in itertools.product((False,True),repeat=2):
        for n in range(1,4):
            for spans in itertools.product(itertools.product(['唐','李白','司馬遷'],[False,True]),repeat=n):
                text = ''.join(annotate(*a) for a in spans)
                result = fn_shape(text,vertical,full)
                raw = fn_shape(''.join(s for s,_ in spans),vertical)
                assert result[::2]==raw and len(result)==2*len(raw)
                idx = 1
                for num,(s,is_title) in enumerate(spans):
                    marks = annotate(s,is_title)[1::2]
                    for k,mark in enumerate(marks):
                        trim = int(num>0 and k==0) + 2*int(num+1<n and k==len(s)-1)
                        if not full:
                            trim = ALLOWED[ord(mark)-FIRST]
                        expected = (base + vertical*len(KEYS) + KEYS.index((ord(mark)-FIRST,trim)))
                        assert result[idx]==(expected,0,0,0,120 if vertical else 0), (text,idx,result)
                        idx+=2
                count+=1
        for cp,vs in variations(src):
            if 0x4e00 <= cp <= 0x9fff and 0xfe00 <= vs <= 0xfe0f:
                seq = chr(cp)+chr(vs)
                actual = fn_shape(annotate(seq), vertical,full)
                assert actual[:1] == fn_shape(seq,vertical) and len(actual)==2
                assert actual[-1][0]==base+vertical*len(KEYS)+KEYS.index((3,0 if full else 3))
                break
        else:
            raise ValueError('no SVS test case')
    print(path.name,len(before),'original bases,',len(variations(src)),'original variations,',
          count,'horizontal/vertical span cases and 4 SVS cases passed')

if __name__ == '__main__':
    import sys
    root, out = map(Path,sys.argv[1:])
    for style in ['Sans','Serif']:
        for region,lang in [('HK','zh-HK'),('TC','zh-Hant'),('SC','zh-Hans')]:
            test(out/f'CJKFont1Marks{style}{region}-Regular.otf',
                 root/style/'OTC'/f'Noto{style}CJK-Regular.ttc',REGIONS[region],lang)
