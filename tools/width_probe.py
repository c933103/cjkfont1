"""Probe isolated advances and Cyrillic localization in the 0.113 Regular ZIPs."""
import argparse
import csv
from pathlib import Path
from zipfile import ZipFile

import uharfbuzz as hb

from full_unicode import regular_coverage


SAMPLES = {
    "Latin": ("iW", "Latn", "en"),
    "Greek": ("ιΩ", "Grek", "el"),
    "Cyrillic": ("гЖ", "Cyrl", "ru"),
    "kana": ("あいっカトィ", "Kana", "ja"),
    "Han": ("漢字", "Hani", "und"),
    "Hangul": ("가한글", "Hang", "ko"),
    "ASCII": (".,()", "Hang", "ko"),
    "CJK": ("、。，「」（）！？", "Hani", "und"),
}
LANG = dict(JP="ja", KR="ko", HK="zh-HK", MO="zh-MO", TC="zh-TW", SC="zh-CN", KX="und")


def shape(font, char, script, lang, feature=None):
    buf = hb.Buffer()
    buf.add_str(char)
    buf.direction, buf.script, buf.language = "ltr", script, lang
    hb.shape(font, buf, {feature: True} if feature else {})
    info, = buf.glyph_infos
    pos, = buf.glyph_positions
    if not info.codepoint:
        raise ValueError((char, script, lang, feature))
    return info.codepoint, pos.x_advance


def hangul_range(font):
    buf = hb.Buffer()
    buf.add_codepoints(list(range(0xAC00, 0xD7A4)))
    buf.direction, buf.script, buf.language = "ltr", "Hang", "ko"
    hb.shape(font, buf)
    if len(buf.glyph_infos) != 11172 or any(not g.codepoint for g in buf.glyph_infos):
        raise ValueError("incomplete modern Hangul syllables")
    return " ".join(map(str, sorted({p.x_advance for p in buf.glyph_positions})))


def measure(face):
    name = face.get_name(1).removesuffix(" Part 1")
    region = name.removesuffix(" Name and Title Mark").split()[-1]
    font = hb.Font(face)
    sample = "бвгджзийклмнптцшщъью"
    reference = [shape(font, c, "Cyrl", "ru")[0] for c in sample]
    changed = []
    for lang in ("bg", "sr", "mk"):
        changed.append(sum(shape(font, c, "Cyrl", lang)[0] != gid
                           for c, gid in zip(sample, reference)))
    for group, (chars, script, lang) in SAMPLES.items():
        if group in ("Han", "CJK"):
            lang = LANG[region]
        widths = []
        for feature in (None, "palt", "pwid", "halt"):
            values = [shape(font, c, script, lang, feature)[1] for c in chars]
            widths.append(" ".join(map(str, values)))
        regional = [shape(font, c, script, LANG[region])[1] for c in chars]
        yield [name, face.upem, group, chars, script, lang, *widths,
               LANG[region], " ".join(map(str, regional)),
               hangul_range(font) if group == "Hangul" else "-",
               *(changed if group == "Cyrillic" else ["-", "-", "-"])]


def audit(folder, output):
    expected = {name for name, _, _ in regular_coverage(folder)}
    rows = []
    for family in ("Sans", "Serif"):
        for mode in ("conventional", "name-title-mark"):
            with ZipFile(folder / f"CJKFont1-0.113-{family}-Regular-{mode}.zip") as z:
                ttc, = [n for n in z.namelist() if n.startswith("CJKFont1Unicode") and n.endswith(".ttc")]
                blob = hb.Blob(z.read(ttc))
                for idx in range(hb.Face(blob).count):
                    face = hb.Face(blob, idx)
                    if face.get_name(1).endswith(" Part 1"):
                        rows.extend(measure(face))
    if {row[0] for row in rows} != expected or len(rows) != 33 * len(SAMPLES):
        raise ValueError("missing or repeated Regular face")
    with output.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("selection upem group sample script lang default palt pwid halt "
                        "region_lang region_default all_Hangul_unique bg_changes sr_changes mk_changes".split())
        writer.writerows(sorted(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("regular", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    audit(args.regular, args.output)
