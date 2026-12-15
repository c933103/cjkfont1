"""Validate serialized collections, including the selected outline after shaping."""

from argparse import ArgumentParser
from ctypes import string_at
from hashlib import sha256
from pathlib import Path
import csv

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
import freetype as ft
import numpy as np
import ots
from scipy.ndimage import label
import uharfbuzz as hb

from build import SHARED, collection, pinned, vertical_forms
from repertoire import (
    EXT_H,
    LANGUAGES,
    MAP,
    PUNCT,
    REGIONS,
    WORK,
    ivd,
    kx,
    resolve,
    rows,
    source_fonts,
    target,
    uvs,
)

BASIC = set(range(0x4E00, 0xA000))
EXT_A = set(range(0x3400, 0x4DC0))
DIRECTIONS = ("ltr", "ttb")


def shape(font, text, lang, direction, script="hani"):
    buf = hb.Buffer()
    buf.add_codepoints(text)
    buf.script, buf.language, buf.direction = script, lang, direction
    hb.shape(font, buf)
    return [g.codepoint for g in buf.glyph_infos]


def pixels(face, gid, size):
    face.set_pixel_sizes(0, size)
    face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_RENDER)
    bm = face.glyph.bitmap
    mask = np.frombuffer(
        string_at(bm._FT_Bitmap.buffer, bm.rows * bm.pitch), dtype=np.uint8
    )
    return mask.reshape(bm.rows, bm.pitch)[:, : bm.width] > 127


def spans(mask):
    cut = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    return cut.reshape(-1, 2)


def raster_checks(path, font, family):
    face = ft.Face(str(path), index=2)
    definitions = {r["form"]: r for r in rows(WORK / "glyphs/parametric/forms.tsv")}
    assert len(definitions) == 203
    for r in rows(MAP / "forms.tsv"):
        c = int(r["base"], 16)
        gid = (
            font.get_nominal_glyph(c)
            if r["selector"] == "-"
            else font.get_variation_glyph(c, int(r["selector"], 16))
        )
        spec = definitions[r["form"]]
        kind, pattern = spec["drawing"], spec["pattern"]
        for size in (192, 384):
            mask = pixels(face, gid, size)
            if kind == "bars":
                bands = spans(mask.any(axis=1))
                actual = "".join(str(len(spans(mask[(a + b) // 2]))) for a, b in bands)
                assert actual == pattern, (hex(c), actual, pattern)
            else:
                if kind == "sign":
                    expected = {
                        "right": 29,
                        "lower-right": 27,
                        "reflect": 21,
                        "rotate": 21,
                        "subtract": 33,
                        "ah": 2,
                    }.get(pattern, 1)
                elif kind in ("hook", "ruby"):
                    expected = {"hook": 4, "ruby": 5}[kind]
                else:
                    value = int(pattern)
                    if kind in ("horizontal", "vertical"):
                        expected = (
                            value
                            if value <= 5
                            else value - 5 if kind == "horizontal" else 1
                        )
                    else:
                        expected = 2 if kind == "tally" and value == 4 else 1
                actual = label(mask, np.ones((3, 3)))[1]
                assert actual == expected, (path, hex(c), size, actual, expected)
    if family == "Sans":
        # Two full blocks should also be reachable at the rasterizer.
        for size in (192, 384):
            seen = set()
            for r in rows(MAP / "sans.tsv"):
                c = int(r["base"], 16)
                gid = face.get_char_index(c)
                assert gid and gid == font.get_nominal_glyph(c)
                mask = pixels(face, gid, size)
                assert mask.any() and mask.tobytes() not in seen
                seen.add(mask.tobytes())
            assert len(seen) == 26


def equal_ink(original, src, output, gid):
    for metric in ("get_glyph_h_advance", "get_glyph_v_advance", "get_glyph_v_origin"):
        assert getattr(output, metric)(gid) == getattr(original, metric)(src), (
            metric,
            gid,
            src,
        )
    a, b = RecordingPen(), RecordingPen()
    original.draw_glyph_with_pen(src, a)
    output.draw_glyph_with_pen(gid, b)
    assert a.value == b.value, ("changed outline", src, gid)


def source_ids():
    root = WORK / "glyphs"
    recipes = root / "parametric"
    universal = [r["form"] for r in rows(recipes / "forms.tsv")]
    extra = {r["form"] for r in rows(recipes / "sans.tsv")}
    assert len(universal) == len(set(universal)) and set(universal).isdisjoint(extra)
    for file, expected in [("forms.tsv", set(universal)), ("sans.tsv", extra)]:
        linked = [r["form"] for r in rows(MAP / file)]
        assert len(linked) == len(expected) and set(linked) == expected
    for family in ("Sans", "Serif"):
        old = root / (family + "-Regular")
        used = {r["form"] for r in rows(old / "donors.tsv")}
        used.update(p.stem for p in old.rglob("*.glif"))
        assert used.isdisjoint(set(universal) | extra)


def mixed_text(old, out, lang, direction, bind):
    # Check glyph substitution and positioning on unchanged script runs.
    for script, sample in [
        ("latn", "AV office café Ω Ж"),
        ("kana", "「がカナ・ガー。」"),
        ("hang", "각한글"),
        ("bopo", "ㄅㄆㄇㄈ"),
        ("hani", "、。！？：；，．"),
    ]:

        def run(f):
            b = hb.Buffer()
            b.add_str(sample)
            b.script, b.language, b.direction = script, lang, direction
            hb.shape(f, b)
            metrics = [
                (p.x_advance, p.y_advance, p.x_offset, p.y_offset)
                for p in b.glyph_positions
            ]
            return [g.codepoint for g in b.glyph_infos], metrics

        prev, a = run(old)
        current, b = run(out)
        assert a == b and len(prev) == len(current), (script, lang, direction)
        for gid, src in zip(current, prev):
            bind(gid, src)


def check(path):
    family, weight = path.stem.removeprefix("CJKFont1Unicode").split("-")
    original = source_fonts(pinned(collection(family, weight)))
    forms, inventory = resolve(original, family)
    vertical = vertical_forms(original)
    base = set(original[0].face.unicodes)
    data = path.read_bytes()
    blob = hb.Blob(data)
    count = hb.Face(blob).count
    editions = count // 2
    assert count == (24 if len(original) == 10 else 12)
    result = ots.sanitize(str(path), capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:])
    faces = [hb.Font(hb.Face(blob, i)) for i in range(count)]
    parts = [set(faces[n].face.unicodes) for n in (0, editions)]
    combined = set.union(*parts)
    assert parts[0].isdisjoint(parts[1]) and combined == base | set(forms)
    assert BASIC | EXT_A <= combined
    for lo, hi in [
        (0x2FF0, 0x3000),
        (0x31A0, 0x31F0),
        (0x4DC0, 0x4E00),
        (0x1D300, 0x1D380),
    ]:
        assert set(range(lo, hi)) & target("text") <= combined
    assert combined - target("text") == {0xAD}
    new_ext = [f.get_nominal_glyph(EXT_H) for f in faces[:6]]
    assert new_ext[0] != new_ext[2] and len(set(new_ext)) == 2
    historical = kx(family)
    pairs = sorted(inventory[0])
    ivs = {p for p in pairs if p[1] >= 0xE0100}
    assert len(ivs) == 17246 and len(pairs) - len(ivs) == 425
    assert ivd()["Adobe-Japan1"] | ivd()["KRName"] <= ivs
    sequence = [x for p in pairs for x in p]
    punct_indices = [n for n, p in enumerate(pairs) if p[0] in PUNCT]
    names = set()
    for part, codes in enumerate(parts):
        start = part * editions
        known = {}
        shared = None
        han = sorted((codes & target("Han")) - set(forms))
        for i in range(editions):
            idx = i + start
            out = faces[idx]
            reg = REGIONS[i % 6]
            j = min(i % 6, 4) + (5 if i >= 6 else 0)
            old = original[j]
            assert set(out.face.unicodes) == codes
            with TTFont(path, fontNumber=idx, lazy=True) as tt:
                offsets = tuple(tt.reader.tables[tag].offset for tag in SHARED)
                ps = tt["name"].getDebugName(6)
                assert ps not in names and reg + f"Part{part+1}-" + weight in ps
                names.add(ps)
                if shared is None:
                    shared = offsets
                    order = tt.getGlyphOrder()
                    assert len(order) == out.face.glyph_count <= 65535
                    gids = [0] + [int(n[3:]) for n in order[1:]]
                assert shared == offsets

            def bind(gid, src):
                assert gid and src
                if gid in known:
                    assert known[gid] == src, (idx, gid, known[gid], src)
                else:
                    known[gid] = src

            for c in codes & base:
                src = historical.get(c) if reg == "KX" else None
                bind(out.get_nominal_glyph(c), src or old.get_nominal_glyph(c))
            found = uvs(out)
            if part == 0:
                assert found.keys() == inventory[j].keys()
                for p, src in inventory[j].items():
                    if isinstance(src, int):
                        bind(found[p], src)
                for p, gid in uvs(old).items():
                    assert known[found[p]] == gid
                for c in (0x845B, 0x8FBB):
                    assert found[c, 0xE0102] != found[c, 0xE0103]
                if reg != "SC":
                    bind(new_ext[i % 6], inventory[j][EXT_H, 0xE0100])
                for c in forms:
                    gid = out.get_nominal_glyph(c)
                    assert out.get_glyph_h_advance(gid) == 1000
                    assert out.get_glyph_v_advance(gid) == -1000
                    assert out.get_glyph_v_origin(gid) == (500, 880)
                selected = [found[p] for p in pairs]
            else:
                assert not found
            for lang in LANGUAGES:
                for direction in DIRECTIONS:
                    if part == 0:
                        mixed_text(old, out, lang, direction, bind)
                        actual = shape(out, sequence, lang, direction)
                        assert len(actual) == len(pairs)
                        if direction == "ttb":
                            for n in punct_indices:
                                src = inventory[j][pairs[n]]
                                bind(actual[n], vertical.get(src, src))
                                actual[n] = selected[n]
                        if actual != selected:
                            n = next(
                                k for k, g in enumerate(actual) if g != selected[k]
                            )
                            raise AssertionError(
                                (ps, lang, direction, pairs[n], actual[n], selected[n])
                            )
                        sc = lang == "zh-Hans" or (lang == "und" and reg == "SC")
                        assert shape(out, [EXT_H], lang, direction) == [
                            new_ext[2 if sc else 0]
                        ]
                    expected = shape(old, han, lang, direction)
                    actual = shape(out, han, lang, direction)
                    assert len(actual) == len(expected) == len(han)
                    if reg == "KX":
                        for k, c in enumerate(han):
                            if c in historical:
                                expected[k] = historical[c]
                    for c, src, gid in zip(han, expected, actual):
                        assert known.get(gid, gids[gid]) == src, (
                            ps,
                            lang,
                            direction,
                            hex(c),
                            src,
                            gid,
                        )
                        if gid not in known:
                            bind(gid, src)
        # Layout, cmap and name tables differ. Outlines and metrics are
        # physically shared by all faces of a part. Compare each once.
        for gid, src in known.items():
            equal_ink(original[0], src, faces[start], gid)
    raster_checks(path, faces[2], family)
    print(f"{path.name}: {editions} editions OK", flush=True)
    return [
        family,
        weight,
        editions,
        len(combined & target("text")),
        len(combined & target("Han")),
        len(combined - base),
        len(ivs),
        len(pairs) - len(ivs),
        len(parts[0]),
        len(parts[1]),
        faces[0].face.glyph_count,
        faces[editions].face.glyph_count,
        editions * len(pairs) * len(LANGUAGES) * 2,
        sha256(data).hexdigest(),
    ]


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("table", type=Path)
    cli.add_argument("fonts", nargs="+", type=Path)
    args = cli.parse_args()
    fieldnames = "family weight editions text Han added_scalars IVS SVS part1_scalars part2_scalars part1_glyphs part2_glyphs shaped_pairs sha256"
    source_ids()
    records = [check(p) for p in args.fonts]
    with args.table.open("w", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(fieldnames.split())
        writer.writerows(records)
