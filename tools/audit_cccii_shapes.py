"""Probe CCCII compatibility pairs in original HK and TC Regular faces via HarfBuzz."""
import argparse
import csv
import ctypes as ct
import ctypes.util
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from hashlib import sha256
import unicodedata as ud

from fontTools.ttLib import TTCollection
from fontTools.pens.recordingPen import RecordingPen
from audit_roundtrips import load, sources, svs_map, points, han


def probe(path, index, lang, face, pairs, summary, details, groups, layers, review):
    hb = ct.CDLL(ct.util.find_library("harfbuzz") or "libharfbuzz.so.0")
    p, s, i, u = ct.c_void_p, ct.c_char_p, ct.c_int, ct.c_uint32

    def fn(name, result, *args):
        f = getattr(hb, "hb_" + name)
        f.restype, f.argtypes = result, args
        return f

    blob = fn("blob_create_from_file", p, s)(str(path).encode())
    source = fn("face_create", p, p, u)(blob, index)
    font = fn("font_create", p, p)(source)
    fn("ot_font_set_funcs", None, p)(font)
    buf = fn("buffer_create", p)()
    language = fn("language_from_string", p, s, i)(lang.encode(), -1)
    glyphs = face.getGlyphSet()
    uv = {(cp, vs) for table in face["cmap"].tables if table.format == 14
          for vs, records in table.uvsDict.items() for cp, _ in records}

    @lru_cache(maxsize=None)
    def shape(value, direction):
        fn("buffer_reset", None, p)(buf)
        fn("buffer_add_utf8", None, p, s, i, u, i)(buf, value.encode(), -1, 0, -1)
        fn("buffer_set_language", None, p, p)(buf, language)
        fn("buffer_set_direction", None, p, u)(buf, direction)
        fn("buffer_guess_segment_properties", None, p)(buf)
        fn("shape", None, p, p, p, u)(font, buf, None, 0)
        count = u()
        info = fn("buffer_get_glyph_infos", ct.POINTER(u), p, p)(buf, ct.byref(count))
        return info[0] if count.value == 1 else 0

    @lru_cache(maxsize=None)
    def drawing(gid):
        pen = RecordingPen()
        glyphs[face.getGlyphName(gid)].draw(pen)
        return sha256(repr(pen.value).encode()).digest()

    try:
        name = face["name"].getDebugName(1)
        for direction, mode in ((4, "horizontal"), (6, "vertical")):
            available = distinct = supported = reproduced = 0
            for key, compat, seq in pairs:
                base = seq[0]
                g, b, v = [shape(t, direction) for t in (compat, base, seq)]
                mapped = tuple(map(ord, seq)) in uv
                both = bool(g and b)
                different = both and drawing(g) != drawing(b)
                match = bool(mapped and g and v and drawing(g) == drawing(v))
                available += both
                distinct += different
                supported += mapped
                reproduced += match
                details.writerow([name, mode, key, points(compat), points(seq), g, b, v,
                                  int(mapped), int(different), int(match)])
            summary.writerow([name, mode, len(pairs), available, distinct, supported, reproduced])
            total = missing = same = different = 0
            for group in groups:
                for (k1, t1), (k2, t2) in combinations(group, 2):
                    g1, g2 = shape(t1, direction), shape(t2, direction)
                    total += 1
                    if not (g1 and g2):
                        missing += 1
                        result = "unavailable"
                    elif drawing(g1) == drawing(g2):
                        same += 1
                        result = "same-commands"
                    else:
                        different += 1
                        continue
                    review.writerow([name, mode, k1, points(t1), k2, points(t2), result])
            layers.writerow([name, mode, total, missing, same, different])
    finally:
        for typ, obj in (("buffer", buf), ("font", font), ("face", source), ("blob", blob)):
            fn(typ + "_destroy", None, p)(obj)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    data = load(args.output / "cache", args.offline)
    svs = svs_map(data["svs"])
    # Six planes per layer. Exclude later script areas and non-Han rows.
    cells = defaultdict(list)
    for code, ch in sources(data, "CCCII"):
        plane = int(code[:2], 16) - 0x21
        if 0 <= plane < 72 and han(ch):
            cells[plane % 6, code[2:]].append((code, ch))
    groups = [sorted(g) for g in cells.values() if len(g) > 1]
    pairs = [(k, ch, svs[ch]) for k, ch in sources(data, "CCCII") if ch in svs]
    if len(pairs) != 72 or any(ud.normalize("NFC", c) != seq[0] for k, c, seq in pairs):
        raise ValueError("Unexpected compatibility set")
    with (args.output / "cccii-shapes.tsv").open("w", encoding="utf-8", newline="") as brief, \
            (args.output / "shape-details.tsv").open("w", encoding="utf-8", newline="") as full, \
            (args.output / "cccii-layers.tsv").open("w", encoding="utf-8", newline="") as stats, \
            (args.output / "layer-review.tsv").open("w", encoding="utf-8", newline="") as findings:
        layers = csv.writer(stats, delimiter="\t", lineterminator="\n")
        review = csv.writer(findings, delimiter="\t", lineterminator="\n")
        layers.writerow("face mode pairs unavailable same_commands different_commands".split())
        review.writerow("face mode code1 unicode1 code2 unicode2 result".split())
        summary = csv.writer(brief, delimiter="\t", lineterminator="\n")
        details = csv.writer(full, delimiter="\t", lineterminator="\n")
        summary.writerow("face mode cases both_render different_commands svs_mapped svs_matches_compat".split())
        details.writerow("face mode key compat svs compat_gid base_gid svs_gid explicit different matches".split())
        for style in ("Sans", "Serif"):
            path = Path(style) / "OTC" / f"Noto{style}CJK-Regular.ttc"
            with TTCollection(path, lazy=True) as fonts:
                for index, face in enumerate(fonts):
                    region = face["name"].getDebugName(1).split()[-1]
                    if region in ("TC", "HK"):
                        lang = "zh-HK" if region == "HK" else "zh-TW"
                        probe(path, index, lang, face, pairs, summary, details, groups, layers, review)


if __name__ == "__main__":
    main()
