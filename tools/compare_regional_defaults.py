"""Compare 0.111 Sans Regular regional drawings and language selection."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen


def outline(font, gid):
    pen = RecordingPen()
    font.draw_glyph_with_pen(gid, pen)
    return pen.value


def shape(font, codes, lang):
    buf = hb.Buffer()
    buf.add_codepoints(codes)
    buf.direction, buf.script, buf.language = "ltr", "Hani", lang
    hb.shape(font, buf)
    return [(g.cluster, g.codepoint) for g in buf.glyph_infos]


def main(folder):
    data = Path(__file__).resolve().parents[1] / "work"
    with (data / "mappings/unicode/mscs.tsv").open() as f:
        defaults = {int(r["scalar"], 16) for r in csv.DictReader(f, delimiter="\t")
                    if r["scalar"] != "-" and r["form"] != "-"}
    with (data.parent / "CJKFont1/Unicode/0.111/coverage.tsv").open() as f:
        sums = next(r for r in csv.DictReader(f, delimiter="\t")
                    if (r["family"], r["weight"]) == ("Sans", "Regular"))
    with (data / "reports/targets-18.0.0.tsv").open() as f:
        spans = next(r["inclusive_hex_ranges"] for r in csv.DictReader(f, delimiter="\t")
                     if r["group"] == "Han")
    han = set()
    for span in spans.split():
        limits = span.split("..")
        han.update(range(int(limits[0], 16), int(limits[-1], 16) + 1))
    assert len(defaults) == 348 and len(han) == 102999
    seen, changed, localized = set(), set(), set()
    for bank, key in (("Unicode", "sha256"), ("Han", "han_sha256")):
        raw = (folder / f"CJKFont1{bank}Sans-Regular.ttc").read_bytes()
        assert sha256(raw).hexdigest() == sums[key]
        blob = hb.Blob(raw)
        for offset in (0, 14):
            sc, hk, mo = [hb.Font(hb.Face(blob, offset + i)) for i in (2, 4, 6)]
            codes = set(hk.face.unicodes) & han
            assert codes == set(mo.face.unicodes) & han == set(sc.face.unicodes) & han
            assert not seen & codes
            seen.update(codes)
            for c in codes:
                h, m = hk.get_nominal_glyph(c), mo.get_nominal_glyph(c)
                assert h and m
                if outline(hk, h) != outline(mo, m):
                    changed.add(c)
            # Within each bank the regional faces share outlines. Compare
            # every MSCS default after shaping singly to isolate language effects.
            for c in codes & defaults:
                (a,), (b,) = shape(hk, [c], "zh-HK"), shape(mo, [c], "zh-MO")
                if outline(hk, a[1]) != outline(mo, b[1]):
                    localized.add(c)
            group = sorted(codes)
            reference = shape(sc, group, "zh-CN")
            for lang in ("zh-SG", "zh-MY"):
                assert shape(sc, group, lang) == reference, (bank, offset, lang)
            print(bank, offset, len(group), "Han,", len(changed & codes), "changed")
    assert seen == han and changed <= defaults
    assert changed == localized
    print("HK/MO different nominal outlines", len(changed), "of", len(seen))
    print("HK/MO different language-shaped outlines among MSCS", len(localized), "/", len(defaults))
    print("First nominal examples", " ".join(f"{chr(c)} U+{c:04X}" for c in sorted(c for c in changed if 0x4E00 <= c < 0xA000)[:12]))
    print("SC horizontal glyph runs match zh-CN for zh-SG and zh-MY")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Extracted 0.111 Sans Regular directory")
    main(parser.parse_args().folder)
