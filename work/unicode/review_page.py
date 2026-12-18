"""Make a searchable local specimen using only the exported Regular fonts."""

from argparse import ArgumentParser
from base64 import b64encode
from ctypes import string_at
from io import BytesIO
import json
from pathlib import Path
from PIL import Image
import freetype as ft
from compare_preview import read
from repertoire import MAP, rows, symbols, uvs
from verify import shape


def index(name):
    return {(int(r["base"], 16), int(r["selector"], 16)): r for r in rows(MAP / name)}


def proof(folder, family, targets):
    tiles = {}
    for i, part in enumerate(read(folder, family)):
        bank = "Unicode" if i < 2 else "Han"
        face = ft.Face(
            str(folder / f"CJKFont1{bank}{family}-Regular.ttc"),
            index=(i % 2) * len(part),
        )
        face.set_pixel_sizes(0, 96)
        mapping = uvs(part[0])
        for p in targets & mapping.keys():
            assert p not in tiles
            gid = mapping[p]
            assert [gid] == shape(part[0], list(p), "ja", "ltr")
            face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_RENDER)
            b = face.glyph.bitmap
            assert b.width and b.rows
            mask = Image.frombytes(
                "L",
                (b.width, b.rows),
                string_at(b._FT_Bitmap.buffer, b.rows * b.pitch),
                "raw",
                "L",
                b.pitch,
            )
            tile = Image.new("L", (108, 108), 255)
            width = round(part[0].get_glyph_h_advance(gid) * 96 / 1000)
            tile.paste(
                0,
                (
                    (108 - width) // 2 + face.glyph.bitmap_left,
                    90 - face.glyph.bitmap_top,
                ),
                mask,
            )
            data = BytesIO()
            tile.save(data, "WEBP", lossless=True, method=3)
            tiles[p] = b64encode(data.getvalue()).decode()
    assert targets == tiles.keys()
    return tiles


def generate(folder, dest):
    old = index("jis-chart.tsv")
    new = index("review.tsv")
    extra = index("svs-gaps.tsv")
    audit = index("regular-chart.tsv")
    assert old.keys() | new.keys() == audit.keys()
    requested = audit.keys() | symbols().keys()
    sans, serif = (proof(folder, f, requested) for f in ("Sans", "Serif"))
    records = []
    for p in sorted(requested):
        c, v = p
        fields = audit.get(p, {})
        if p in old:
            r = old[p]
            group = "JIS"
            name = r["MJ"]
            note = r["status"] + " · " + r["donor"] + " → " + r["chosen"]
            if c == 0x59FF and v == 0xE0103:
                note = "corrected-MJ · Sans custom stroke, Serif E0102 · MJ differs from HD"
            elif r["chosen"] == "E0102":
                note += " · MJ differs from HD"
            elif r["chosen"].startswith("g0"):
                note += " · continuous sweep"
        elif p in new:
            r = new[p]
            group = "IVS"
            name = " / ".join(r[t] for t in ("MJ", "HD") if r[t] != "-")
            note = r["decision"] + " · " + r["source"]
        else:
            r = {}
            group = "SVS"
            name = extra[p]["description"]
            note = symbols()[p]["form"]
        records.append(
            [
                f"{c:X}",
                f"{v:X}",
                group,
                name,
                note,
                fields.get("MJ_page", "-"),
                fields.get("HD_page", "-"),
                r.get("AJ_page", "-"),
                sans[p],
                serif[p],
            ]
        )
    dest.write_text(
        PAGE.replace(
            "__ROWS__",
            json.dumps(records, ensure_ascii=False, separators=(",", ":")).replace(
                "</", "<\\/"
            ),
        ),
        encoding="utf8",
    )


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CJKFont1 0.113 · Selector review</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1120px;font:16px/1.45 system-ui;color:#17344b;background:#f4f6f8;padding:20px}h1{font-size:clamp(24px,4vw,38px);margin:4px 0 8px;letter-spacing:-1px}p{max-width:790px;margin:6px 0 12px}small{font-size:13px;color:#486072}strong,a{color:#00665f}a{margin-right:10px}nav{display:flex;flex-wrap:wrap;gap:8px;align-items:center;position:sticky;top:0;background:#f4f6f8;padding:10px 0;z-index:1}input,select,button{border:1px solid #aec3cd;border-radius:6px;padding:10px;background:white;font:inherit;color:inherit;min-width:0}input{flex:1;min-width:155px}button{cursor:pointer}button:disabled{opacity:.4}#grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(306px,100%),1fr));gap:12px}article{background:white;box-shadow:0 1px 3px #17344b14;border:1px solid #dee6e9;border-radius:8px;padding:14px;overflow-wrap:anywhere}article div{display:flex;justify-content:space-between}figure{margin:4px;text-align:center}img{display:block;width:108px;max-width:100%;margin:auto}figcaption{font-size:13px}code{font-weight:bold;color:#16354e;font-size:16px}footer{margin:20px auto;color:#536a78;font-size:13px}#count{min-width:102px}
</style><body>
<small>CJKFont1 &nbsp; / &nbsp; Unicode 0.113 &nbsp; / &nbsp; Regular</small>
<h1>Selector review</h1>
<p>Compare the exported Sans and Serif forms for 2,435 former JIS matches, 1,359 added IVS and 45 added SVS. Each square shows a full em with its sidebearings. The previews use the JP edition in horizontal text.</p>
<p><small>MJ, HD and AJ links open the relevant pages of the official IVD charts online. AJ shows the original donor. The arrow records the resulting choice. Automated corroboration supports a match but cannot certify a design. Provisional forms need closer review.</small></p>
<nav><select id="group" aria-label="Filter"><option value="">All sequences</option><option value="changed" selected>5 corrections</option><option>JIS</option><option>IVS</option><option>SVS</option><option value="uncertain">Provisional</option><option value="evidence">Corroborated</option></select>
<input aria-label="Search" id="query" placeholder="U+6B21, MJ014749, 次 …"><button id="prev" aria-label="Previous page">←</button><span id="count"></span><button id="next" aria-label="Next page">→</button></nav>
<main id="grid"></main>
<footer>Reference set 2026-08-03 · Unicode 18.0 · CJKFont1 font software under SIL OFL 1.1. MJ identifiers derived from the IPA MJ Character Information List 006.02 under CC BY-SA 2.1 JP. <a href="https://github.com/c933103/cjkfont1/tree/unicode/selector-sources-0112/work/mappings/unicode">Sources and notices</a></footer>
<script>
const entries=__ROWS__;
const el=id=>document.getElementById(id), size=24, groups=['Moji_Joho','Hanyo-Denshi','Adobe-Japan1'];
let page=0;
function render(){
 const g=el('group').value,q=el('query').value.trim().replace(/U[+]/gi,'').toLowerCase();
 const rows=entries.filter(r=>(!g||r[2]===g||(g==='changed'&&r[4].startsWith('corrected'))||(g==='uncertain'&&r[4].includes('provisional'))||(g==='evidence'&&r[4].startsWith('corroborated')))&&
 (r.slice(0,5).join(' ').toLowerCase().includes(q)||String.fromCodePoint(parseInt(r[0],16),parseInt(r[1],16)).includes(q)));
 const start=page*size;
 el('count').textContent=rows.length?(start+1)+'–'+Math.min(start+size,rows.length)+' / '+rows.length:'0 results';
 el('prev').disabled=!page;el('next').disabled=start+size>=rows.length;
 el('grid').innerHTML=rows.slice(start,start+size).map(r=>{
 const links=groups.map((col,i)=>r[5+i]==='-'?'':'<a rel="noopener" target="_blank" href="https://www.unicode.org/ivd/data/2026-08-03/IVD_Charts_'+col+'.pdf#page='+r[5+i]+'">'+['MJ','HD','AJ'][i]+' p'+r[5+i]+'</a>').join('');
 const panels=['Sans','Serif'].map((name,i)=>'<figure><img alt="'+name+' U+'+r[0]+' '+r[1]+'" src="data:image/webp;base64,'+r[8+i]+'"><figcaption>'+name+'</figcaption></figure>').join('');
 return '<article><div><code>U+'+r[0]+' '+r[1]+'</code><strong>'+r[2]+'</strong></div><div>'+panels+'</div><p>'+r[3]+'<br><small>'+r[4]+'</small></p>'+links+'</article>';
 }).join('');
}
for(const id of ['group','query'])el(id).oninput=()=>{page=0;render()};
for(const id of ['prev','next'])el(id).onclick=()=>{page+=id==='prev'?-1:1;render();window.scrollTo(0,0)};
render();
</script></body></html>"""

if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("fonts", type=Path)
    cli.add_argument("dest", type=Path)
    args = cli.parse_args()
    generate(args.fonts, args.dest)
