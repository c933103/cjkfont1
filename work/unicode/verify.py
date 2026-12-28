"""Validate serialized collections, including the selected outline after shaping."""

from argparse import ArgumentParser
from ctypes import string_at
from hashlib import sha256
from pathlib import Path
import csv

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib import TTFont
import freetype as ft
import numpy as np
import ots
from scipy.ndimage import label
import uharfbuzz as hb

from build import hooked_top, symbol_art, SHARED, collection, pinned, vertical_forms
from extension import (
    assignments,
    EXT_B,
    records,
    SOURCES,
    additions,
    protected_targets,
    compile_drawings,
)
from artwork import WEIGHTS
from mono_hangul import HALFWIDTH
from verify_mono import check_mono
from repertoire import (
    symbols,
    EXT_H,
    LANGUAGES,
    MAP,
    PUNCT,
    REGIONS,
    WORK,
    ivd,
    kx,
    macao,
    expand,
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


def symbol_scripts(font):
    """Check script selection and ignored selectors on the actual exported face."""

    def clean(sequence, lang, direction):
        b = hb.Buffer()
        b.add_codepoints(sequence)
        b.script, b.language, b.direction = "hani", lang, direction
        b.flags = hb.BufferFlags.REMOVE_DEFAULT_IGNORABLES
        hb.shape(font, b)
        return [i.codepoint for i in b.glyph_infos]

    for p in symbols():
        for direction in DIRECTIONS:
            expected = shape(font, list(p), "ja", direction)
            for script, lang in [
                ("mong", "sjo"),
                ("latn", "en"),
                ("zyyy", "und"),
                ("hani", "zh-HK"),
            ]:
                assert shape(font, list(p), lang, direction, script) == expected, (
                    p,
                    script,
                    lang,
                    direction,
                )
    for c in (0x30, 0x2018, 0x2248, 0x31DD, 0x59FF, 0x6B21, 0x908A):
        if not font.get_nominal_glyph(c):
            continue
        for v in (0xFE0D, 0xE01EF):
            assert not font.get_variation_glyph(c, v)
            for lang in LANGUAGES:
                for direction in DIRECTIONS:
                    assert clean([c, v], lang, direction) == clean([c], lang, direction)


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
    for cp in (0x2BB37, 0x2D25D):
        pen = RecordingPen()
        font.draw_glyph_with_pen(font.get_nominal_glyph(cp), pen)
        left, right = BoundsPen(None), BoundsPen(None)
        count = 0
        for op, args in pen.value:
            getattr(left if count < 2 else right, op)(*args)
            if op == "closePath":
                count += 1
        assert right.bounds[0] - left.bounds[2] >= 15, (
            path,
            cp,
            left.bounds,
            right.bounds,
        )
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


def mixed_text(old, out, lang, direction, bind, mono):
    # Only the three composed Hangul blocks change in these samples.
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
        if mono and script == "hang":
            assert len(a) == 3
            if direction == "ltr":
                a = [(x + 80, y, dx, dy) for x, y, dx, dy in a]
            else:
                a = [(x, y, dx - 40, dy) for x, y, dx, dy in a]
        assert a == b and len(prev) == len(current), (script, lang, direction)
        for gid, src in zip(current, prev):
            bind(gid, src)


def compare_macao(path, font):
    """Bound conversion error after quadratic to CFF conversion and rounding."""
    original = SOURCES / "Hei_MSCS.ttf"
    reference = hb.Font(hb.Face(original.read_bytes()))
    source = ft.Face(str(original))
    exported = ft.Face(str(path), index=REGIONS.index("MO"))
    scores = []

    def trim(mask):
        y, x = np.nonzero(mask)
        return mask[y.min() : y.max() + 1, x.min() : x.max() + 1]

    for row in rows(MAP / "mscs.tsv"):
        if row["form"] == "-":
            continue

        def glyph(f):
            if row["selector"] != "-":
                return f.get_variation_glyph(
                    int(row["base"], 16), int(row["selector"], 16)
                )
            return f.get_nominal_glyph(int(row["scalar"], 16))

        a = trim(pixels(source, glyph(reference), 192))
        b = trim(pixels(exported, glyph(font), 192))
        dy, dx = np.subtract(a.shape, b.shape)
        assert abs(dy) <= 3 and abs(dx) <= 3
        pad = np.pad(b, ((3, 3 + dy), (3, 3 + dx)))
        # Dice coefficient over ink only, with at most two pixels of translation.
        total = a.sum() + b.sum()
        score = max(
            2
            * np.count_nonzero(a & pad[y : y + a.shape[0], x : x + a.shape[1]])
            / total
            for x in range(1, 6)
            for y in range(1, 6)
        )
        assert score > 0.95, (path, row["SN"], score)
        scores.append(score)
    assert len(scores) == 427
    return min(scores)


def check_inventories(combined, main):
    raw = (WORK / "regular/hk-inventory.txt").read_text()
    hk, h_source = (expand(s) for s in raw.split("[HKSCS]")[1].split("[Unihan-H]"))
    assert len(hk) == 5033 and len(h_source) == 17669 and (hk | h_source) <= combined
    core = expand((MAP / "iicore.txt").read_text())
    assert len(core) == 9810 and core <= main
    noto = expand((MAP / "noto-cjk.txt").read_text())
    assert len(noto) == 44836 and noto <= combined
    assert set(range(0x2F00, 0x2FD6)) <= combined
    for r in rows(MAP / "mscs.tsv"):
        if r["scalar"] != "-":
            assert int(r["scalar"], 16) in main


def check_regional(out, reg, found):
    defaults, variants = macao()
    alt = {found[p] for p in variants}
    assert len(alt) == 158 and all(alt)
    if reg == "MO":
        nominal = {c: out.get_nominal_glyph(c) for c in defaults}
        assert len(set(nominal.values()) | alt) == 427
        for r in rows(MAP / "mscs.tsv"):
            if r["form"] == "-":
                continue
            if r["scalar"] != "-" and r["selector"] != "-":
                key = int(r["base"], 16), int(r["selector"], 16)
                assert nominal[int(r["scalar"], 16)] == found[key]
    # HKSCS Big5 8862, 8864, 88A3 and 88A5 are input sequences.
    for a in (0xCA, 0xEA):
        for v in (0x304, 0x30C):
            for direction in DIRECTIONS:
                run = shape(out, [a, v], "zh-HK", direction, "latn")
                assert all(run) and run != [out.get_nominal_glyph(a)]


def test_art(strings, name, drawing, width):
    char = strings[name]
    private = char.private
    pen = T2CharStringPen(
        None if private.defaultWidthX == width else width - private.nominalWidthX, None
    )
    drawing.replay(pen)
    expected = pen.getCharString(private=private)
    expected.compile()
    assert char.bytecode == expected.bytecode, name


def verify_slots(path, start, face, slots, bank):
    """Check actual selector outlines against independently regenerated source IDs."""
    raster = ft.Face(str(path), index=start)
    raster.set_pixel_sizes(0, 48)
    with TTFont(path, fontNumber=start, lazy=True) as tt:
        cff = "CFF " in tt
        if cff:
            strings = tt["CFF "].cff.topDictIndex[0].CharStrings
            order = tt.getGlyphOrder()
        else:
            data = tt.reader["glyf"]
            offsets = tt["loca"].locations
        for gid, form in slots.items():
            assert gid and face.get_glyph_h_advance(gid) == 1000
            assert face.get_glyph_v_advance(gid) == -1000 and face.get_glyph_v_origin(
                gid
            ) == (500, 880)
            source = bytes(bank[form])
            if cff:
                char = strings[order[gid]]
                private = char.private
                pen = T2CharStringPen(
                    (
                        None
                        if private.defaultWidthX == 1000
                        else 1000 - private.nominalWidthX
                    ),
                    None,
                )
                Glyph(source).draw(pen, None)
                expected = pen.getCharString(private=private)
                expected.compile()
                assert char.bytecode == expected.bytecode, (path, gid, form)
                raster.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_RENDER)
                bm = raster.glyph.bitmap
                assert (
                    bm.rows
                    and bm.width
                    and any(string_at(bm._FT_Bitmap.buffer, bm.rows * bm.pitch))
                ), (path, gid, form)
            else:
                assert data[offsets[gid] : offsets[gid + 1]] == source, (
                    path,
                    gid,
                    form,
                )


def check_selected(font, found, locale, slots, codes):
    ordinary = {font.get_nominal_glyph(c) for c in codes}
    for p, form in additions()[locale].items():
        if p[0] not in codes:
            continue
        gid = found[p]
        assert gid and gid not in ordinary and slots.setdefault(gid, form) == form, (
            p,
            gid,
            form,
        )
    # Every explicit selector belongs to the part containing its base.
    assert all(c in codes for c, v in found)


def check_extra(path, editions, weight, names, bank):
    data = path.read_bytes()
    b = hb.Blob(data)
    assert hb.Face(b).count == 2 * editions
    result = ots.sanitize(str(path), capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:])
    parts, sizes = [], []
    for part in (3, 4):
        start = (part - 3) * editions
        codes = sorted(hb.Face(b, start).unicodes)
        assert codes and all((c in EXT_B) == (part == 3) for c in codes)
        assert set(codes) <= records().keys()
        parts.append(set(codes))
        order, forms, regions = assignments(codes)
        targets = protected_targets(codes, order, forms)
        slots = {}
        pairs = sorted(targets[0])
        sequence = [x for p in pairs for x in p]
        sizes.append(len(order))
        expected = [[r[c] for c in codes] for r in regions]
        common = None
        renderer = ft.Face(str(path), index=start)
        renderer.set_pixel_sizes(0, 48)
        for gid in range(1, len(order)):
            renderer.load_glyph(gid, ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING)
            bitmap = renderer.glyph.bitmap
            assert (
                bitmap.rows
                and bitmap.width
                and any(string_at(bitmap._FT_Bitmap.buffer, bitmap.rows * bitmap.pitch))
            ), (path, part, gid, forms[gid - 1])
        for i in range(editions):
            locale = min(i % len(REGIONS), 4)
            index = start + i
            face = hb.Font(hb.Face(b, index))
            assert face.face.glyph_count == len(order) <= 65535
            found = uvs(face)
            assert found == targets[locale]
            check_selected(face, found, locale, slots, parts[-1])
            selected = [found[p] for p in pairs]
            rotated = {}
            symbol_slots = {}
            if not part:
                addresses = set()
                ordinary = {out.get_nominal_glyph(c) for c in codes}
                for p, r in symbols().items():
                    g = found[p]
                    assert g not in ordinary and g not in addresses
                    addresses.add(g)
                    key = inventory[j].get(p)
                    if not key:
                        continue
                    assert out.get_glyph_h_advance(g) == widths[key]
                    if r["vertical"] != "-":
                        (v,) = shape(out, list(p), "und", "ttb")
                        assert v != g and v not in ordinary and v not in addresses
                        addresses.add(v)
                        rotated[pairs.index(p)] = v
                        assert -out.get_glyph_v_advance(v) == heights.get(
                            r["vertical"], 1000
                        )
                    if i in (0, 7):
                        symbol_slots[g] = key
                        if r["vertical"] != "-":
                            symbol_slots[v] = r["vertical"]
                if family == "Sans":
                    g = found[0x59FF, 0xE0103]
                    assert (
                        g not in ordinary
                        and g != found[0x59FF, 0xE0102]
                        and g != found[0x59FF, 0xE0100]
                    )
                    if i in (0, 7):
                        symbol_slots[g] = "hooked-top"
                if symbol_slots:
                    with TTFont(path, fontNumber=idx, lazy=True) as tt:
                        strings = tt["CFF "].cff.topDictIndex[0].CharStrings
                        for gid, k in symbol_slots.items():
                            test_art(strings, order[gid], art[k], widths[k])

            assert sorted(face.face.unicodes) == codes
            assert [face.get_nominal_glyph(c) for c in codes] == expected[locale]
            with TTFont(path, fontNumber=index, lazy=True) as font:
                name = font["name"].getDebugName(6)
                assert REGIONS[i % len(REGIONS)] + f"Part{part}-" + weight in name
                assert name not in names
                names.add(name)
                offsets = tuple(
                    font.reader.tables[t].offset
                    for t in ("glyf", "loca", "hmtx", "vmtx", "GSUB")
                )
                if common is None:
                    common = offsets
                    for gid in range(1, len(order)):
                        assert face.get_glyph_h_advance(gid) == 1000
                        assert face.get_glyph_v_advance(gid) == -1000
                        assert face.get_glyph_v_origin(gid) == (500, 880)
                assert offsets == common
            for j, lang in enumerate(LANGUAGES):
                for direction in DIRECTIONS:
                    assert shape(face, sequence, lang, direction) == selected, (
                        name,
                        lang,
                        direction,
                    )
                    actual = shape(face, codes, lang, direction)
                    assert actual == expected[locale if lang == "und" else j], (
                        name,
                        lang,
                        direction,
                    )
        verify_slots(path, start, hb.Font(hb.Face(b, start)), slots, bank)
    return set.union(*parts), [len(p) for p in parts] + sizes, sha256(data).hexdigest()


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
    assert count == (28 if len(original) == 10 else 14)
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
    new_ext = [f.get_nominal_glyph(EXT_H) for f in faces[: len(REGIONS)]]
    assert new_ext[0] != new_ext[2] and len(set(new_ext)) == 2
    art, widths, heights = symbol_art(original, WEIGHTS[family][weight])
    if family == "Sans":
        art["hooked-top"] = hooked_top(original[0])
        widths["hooked-top"] = 1000
    historical = kx(family)
    assert inventory[0].keys().isdisjoint(additions()[0])
    all_pairs = inventory[0].keys() | additions()[0].keys()
    ivs = {p for p in all_pairs if p[1] >= 0xE0100}
    assert len(ivs) == 29642 and len(all_pairs) - len(ivs) == 1063
    expected_counts = {
        "Adobe-Japan1": 14684,
        "KRName": 36,
        "MSARG": 154,
        "CAAPH": 198,
        "Moji_Joho": 11392,
        "Hanyo-Denshi": 13045,
    }
    assert {k: len(v & ivs) for k, v in ivd().items()} == expected_counts
    assert ivs <= set.union(*ivd().values())
    bank = compile_drawings(
        sorted({g for m in additions() for g in m.values()}),
        family,
        WEIGHTS[family][weight],
    )
    names = set()
    defaults, mo_pairs = macao()
    mo_codes = set(defaults)
    for part, codes in enumerate(parts):
        start = part * editions
        slots = {}
        pairs = sorted(p for p in all_pairs if p[0] in codes)
        sequence = [x for p in pairs for x in p]
        punct_indices = [n for n, p in enumerate(pairs) if p[0] in PUNCT]
        known = {}
        shared = mono_shared = None
        han = sorted((codes & target("Han")) - set(forms))
        for i in range(editions):
            idx = i + start
            out = faces[idx]
            reg = REGIONS[i % len(REGIONS)]
            j = min(i % len(REGIONS), 4) + (5 if i >= len(REGIONS) else 0)
            old = original[j]
            mono = part == 0 and i >= len(REGIONS)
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
                if mono:
                    if mono_shared is None:
                        mono_shared = offsets
                    assert mono_shared == offsets
                    for tag in ("CFF ", "hmtx"):
                        k = SHARED.index(tag)
                        assert offsets[k] != shared[k]
                else:
                    assert shared == offsets

            def bind(gid, src):
                assert gid and src
                if gid in known:
                    assert known[gid] == src, (idx, gid, known[gid], src)
                else:
                    known[gid] = src

            for c in codes & base:
                if mono and c in HALFWIDTH:
                    # These aliases now have separate glyph IDs in Mono only.
                    equal_ink(
                        old, old.get_nominal_glyph(c), out, out.get_nominal_glyph(c)
                    )
                    continue
                if reg == "MO" and c in defaults:
                    continue
                src = historical.get(c) if reg == "KX" else None
                bind(out.get_nominal_glyph(c), src or old.get_nominal_glyph(c))
            found = uvs(out)
            assert set(found) == set(pairs)
            check_selected(out, found, j % 5, slots, codes)
            selected = [found[p] for p in pairs]
            rotated = {}
            symbol_slots = {}
            if not part:
                addresses = set()
                ordinary = {out.get_nominal_glyph(c) for c in codes}
                for p, r in symbols().items():
                    g = found[p]
                    assert g not in ordinary and g not in addresses
                    addresses.add(g)
                    key = inventory[j].get(p)
                    if not key:
                        continue
                    assert out.get_glyph_h_advance(g) == widths[key]
                    if r["vertical"] != "-":
                        (v,) = shape(out, list(p), "und", "ttb")
                        assert v != g and v not in ordinary and v not in addresses
                        addresses.add(v)
                        rotated[pairs.index(p)] = v
                        assert -out.get_glyph_v_advance(v) == heights.get(
                            r["vertical"], 1000
                        )
                    if i in (0, 7):
                        symbol_slots[g] = key
                        if r["vertical"] != "-":
                            symbol_slots[v] = r["vertical"]
                if family == "Sans":
                    g = found[0x59FF, 0xE0103]
                    assert (
                        g not in ordinary
                        and g != found[0x59FF, 0xE0102]
                        and g != found[0x59FF, 0xE0100]
                    )
                    if i in (0, 7):
                        symbol_slots[g] = "hooked-top"
                if symbol_slots:
                    with TTFont(path, fontNumber=idx, lazy=True) as tt:
                        strings = tt["CFF "].cff.topDictIndex[0].CharStrings
                        for gid, k in symbol_slots.items():
                            test_art(strings, order[gid], art[k], widths[k])

            for p, src in inventory[j].items():
                if (
                    p[0] in codes
                    and isinstance(src, int)
                    and (reg != "MO" or p not in mo_pairs)
                ):
                    bind(found[p], src)
            for p, gid in uvs(old).items():
                if p[0] in codes and (reg != "MO" or p not in mo_pairs):
                    assert known[found[p]] == gid
            for c in (0x845B, 0x8FBB):
                if c in codes:
                    assert found[c, 0xE0102] != found[c, 0xE0103]
            if part == 0:
                if reg != "SC":
                    bind(new_ext[i % len(REGIONS)], inventory[j][EXT_H, 0xE0100])
                for c in forms:
                    gid = out.get_nominal_glyph(c)
                    advance = out.get_glyph_h_advance(gid)
                    if c < 0x300:
                        assert 0 < advance < 1000
                        if i >= len(REGIONS):
                            assert advance == 500
                    else:
                        assert advance == 1000
                    assert out.get_glyph_v_advance(gid) == -1000
                    assert out.get_glyph_v_origin(gid) == (advance // 2, 880)
                check_regional(out, reg, found)
                symbol_scripts(out)
            for lang in LANGUAGES:
                for direction in DIRECTIONS:
                    if part == 0:
                        mixed_text(old, out, lang, direction, bind, mono)
                    actual = shape(out, sequence, lang, direction)
                    assert len(actual) == len(pairs)
                    if direction == "ttb":
                        for n, vert in rotated.items():
                            assert actual[n] == vert
                            actual[n] = selected[n]
                        for n in punct_indices:
                            src = inventory[j][pairs[n]]
                            bind(actual[n], vertical.get(src, src))
                            actual[n] = selected[n]
                    if actual != selected:
                        n = next(k for k, g in enumerate(actual) if g != selected[k])
                        raise AssertionError(
                            (ps, lang, direction, pairs[n], actual[n], selected[n])
                        )
                    if part == 0:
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
                        if reg == "MO" and c in mo_codes:
                            assert gid == out.get_nominal_glyph(c)
                            continue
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
        # Verify the common source tables, then check the entire Mono fork
        # against the corresponding Sans tables, including unmapped jamo.
        verify_slots(path, start, faces[start], slots, bank)
        for gid, src in known.items():
            equal_ink(original[0], src, faces[start], gid)
    if editions == 2 * len(REGIONS):
        check_mono(path, faces, len(REGIONS))
    raster_checks(path, faces[2], family)
    score = compare_macao(path, faces[REGIONS.index("MO")])
    companion = path.with_name(path.name.replace("Unicode", "Han"))
    extra, counts, digest = check_extra(companion, editions, weight, names, bank)
    assert combined.isdisjoint(extra)
    combined |= extra
    assert {c for c, v in all_pairs} <= combined
    assert target("Han") <= combined
    assert len(combined) == 117730
    assert len(EXT_B & combined) == 42720
    check_inventories(combined, parts[0])
    assert len(names) == editions * 4
    print(f"{path.name}: {editions} editions OK", flush=True)
    return [
        family,
        weight,
        editions,
        len(combined & target("text")),
        len(combined & target("Han")),
        len(combined - base),
        len(ivs),
        len(all_pairs) - len(ivs),
        len(parts[0]),
        len(parts[1]),
        faces[0].face.glyph_count,
        faces[editions].face.glyph_count,
        *counts,
        editions * len(all_pairs) * len(LANGUAGES) * 2,
        f"{score:.5f}",
        sha256(data).hexdigest(),
        digest,
    ]


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("table", type=Path)
    cli.add_argument("fonts", nargs="+", type=Path)
    args = cli.parse_args()
    fieldnames = "family weight editions text Han added_scalars IVS SVS part1_scalars part2_scalars part1_glyphs part2_glyphs part3_scalars part4_scalars part3_glyphs part4_glyphs shaped_pairs min_mscs_dice sha256 han_sha256"
    source_ids()
    paths = dict.fromkeys(
        p.with_name(p.name.replace("CJKFont1Han", "CJKFont1Unicode"))
        for p in args.fonts
    )
    results = [check(p) for p in paths]
    with args.table.open("w", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(fieldnames.split())
        writer.writerows(results)
