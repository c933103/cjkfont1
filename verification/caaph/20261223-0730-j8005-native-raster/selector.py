import freetype,uharfbuzz as hb,json
from fontTools.ttLib import TTFont
from pathlib import Path
rows={}
for w in (400,500,700,900):
 p=Path(f'private-strike-{w}.ttf');data=p.read_bytes();f=TTFont(p)
 g=f.getGlyphID(f.getBestCmap()[0xe013]);ordinary=f.getGlyphID(f.getBestCmap()[0x555a]);ft=freetype.Face(str(p))
 assert freetype.FT_Face_GetCharVariantIndex(ft._FT_Face,0x555a,0xe0107)==g
 buf=hb.Buffer();buf.add_str(chr(0x555a)+chr(0xe0107));buf.guess_segment_properties();hb.shape(hb.Font(hb.Face(data)),buf)
 assert [v.codepoint for v in buf.glyph_infos]==[g];assert ft.get_char_index(0x555a)==ordinary!=g
 del f['EBLC'];del f['EBDT'];f.save(f'private-control-{w}.ttf')
 rows[w]={'expectedGlyph':g,'ordinaryGlyph':ordinary,'ftVariantIndex':g,'hbVariantGlyph':buf.glyph_infos[0].codepoint}
Path('selector.json').write_text(json.dumps(rows,indent=2)+'\n');print(rows)
