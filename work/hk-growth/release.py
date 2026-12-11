"""Package qualifying HK Serif additions from cloned Noto variable outlines."""

import argparse
import hashlib
import csv
from pathlib import Path
import struct
import sys

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.ttLib.sfnt import SFNTWriter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent / p) for p in ("noto-regions", "regular/release", "formats")]
from artwork import Master, WEIGHTS
from fonts import make_growth, save_font
from multipart import partition, collect
from build_off5 import Outlines
from masters import LANG, shape

VERSION = "0.107"


def stamp(font):
    font["head"].fontRevision = float(VERSION)
    t = font["name"]
    for rec in list(t.names):
        if rec.nameID in (3, 5):
            v = "Version " + VERSION if rec.nameID == 5 else VERSION + ";" + t.getDebugName(6)
            t.setName(v, rec.nameID, rec.platformID, rec.platEncID, rec.langID)


def append_off5(original, parts, target):
    old = hb.Font(hb.Face(original.read_bytes()))
    with TTFont(original, lazy=True, recalcTimestamp=False) as base:
        raw = {tag: base.reader[tag] for tag in base.reader.keys()}
        maxp = bytearray(raw["MAXP"])
        n = int.from_bytes(maxp[4:7], "big")
        assert n == old.face.glyph_count
        names = ["g" + str(i) for i in range(n)]
        base.setGlyphOrder(names)
        out = Outlines()
        added = {}
        for file in parts:
            h = hb.Font(hb.Face(file.read_bytes()))
            for cp in sorted(h.face.unicodes):
                assert cp not in added and not old.get_nominal_glyph(cp)
                gid = h.get_nominal_glyph(cp)
                added[cp] = len(names)
                names.append(f"new{cp:X}")
                out.append(
                    h,
                    gid,
                    h.get_glyph_h_advance(gid),
                    -h.get_glyph_v_advance(gid),
                    h.get_glyph_v_origin(gid)[1],
                )
        cmap = base["cmap"]
        base.setGlyphOrder(names)
        for t in cmap.tables:
            if t.isUnicode() and t.format == 12:
                t.cmap.update({cp: names[gid] for cp, gid in added.items()})
        raw["cmap"] = cmap.compile(base)
        total = len(names)
        maxp[4:7] = total.to_bytes(3, "big")
        for pos, value in [(7, out.max_points), (9, out.max_contours)]:
            struct.pack_into(">H", maxp, pos, max(struct.unpack_from(">H", maxp, pos)[0], value))
        raw["MAXP"] = bytes(maxp)
        old_end = struct.unpack_from(">I", raw["LOCA"], 4 * n)[0]
        assert old_end == len(raw["GLYF"])
        raw["GLYF"] += out.data
        raw["LOCA"] += struct.pack(
            ">" + str(len(added)) + "I", *(old_end + i for i in out.offsets[1:])
        )
        for metrics, header, data, limits in [
            ("HMTX", "HHEA", out.horizontal, out.h_limits),
            ("VMTX", "VHEA", out.vertical, out.v_limits),
        ]:
            assert len(raw[metrics]) == 4 * n
            raw[metrics] += data
            h = bytearray(raw[header])
            prior = struct.unpack_from(">Hhhh", h, 10)
            struct.pack_into(
                ">Hhhh",
                h,
                10,
                max(prior[0], limits[0]),
                min(prior[1], limits[1]),
                min(prior[2], limits[2]),
                max(prior[3], limits[3]),
            )
            struct.pack_into(">I", h, 34, total)
            raw[header] = bytes(h)
        head = base["head"]
        for k, v, fn in zip(("xMin", "yMin", "xMax", "yMax"), out.bounds, (min, min, max, max)):
            setattr(head, k, fn(getattr(head, k), v))
        stamp(base)
        for t in ("head", "name"):
            raw[t] = base[t].compile(base)
        with target.open("wb") as fp:
            writer = SFNTWriter(fp, len(raw))
            for t in sorted(raw):
                writer[t] = raw[t]
            writer.close()
    now = hb.Font(hb.Face(target.read_bytes()))
    assert set(now.face.unicodes) == set(old.face.unicodes) | added.keys()
    assert all(now.get_nominal_glyph(cp) == old.get_nominal_glyph(cp) for cp in old.face.unicodes)
    for sel in old.face.variation_selectors:
        assert set(now.face.variation_unicodes(sel)) == set(old.face.variation_unicodes(sel))
        for cp in old.face.variation_unicodes(sel):
            assert now.get_variation_glyph(cp, sel) == old.get_variation_glyph(cp, sel)
    for cp, gid in added.items():
        assert now.get_nominal_glyph(cp) == gid and now.get_glyph_extents(gid).width > 0
        assert shape(now, cp, LANG["HK"]) == shape(now, cp, LANG["HK"], True) == gid
    return len(added)


def build(recipes, folder, *, study=False):
    if not study and hashlib.sha256(recipes.read_bytes()).hexdigest() != "71768dfe01595763fdab1a76e3b38bb5c4d7f964774cfb4d11aa9d3e7f10bc89":
        raise ValueError("The reference-fitted builder reproduces v0.107. Use work/local-forms for new regional assignments.")
    with recipes.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    master = Master("Serif")
    pairs = {int(r["target"], 16): master.shape(r, "HK") for r in rows}
    assert len(pairs) == len(rows) and all(pairs.values())
    groups = partition(pairs.keys())
    for flavor, weights, foldername, ext in [
        ("static", WEIGHTS["Serif"], "OTF", "otf"),
        ("TTF", ["Regular"], "Variable-TTF", "ttf"),
        ("OTF", ["Regular"], "Variable-CFF2", "otf"),
    ]:
        all_paths = []
        for weight in weights:
            paths = []
            for part, cps in groups:
                f = make_growth(
                    master,
                    "Serif",
                    "HK",
                    weight,
                    part,
                    {cp: pairs[cp] for cp in cps},
                    {},
                    "CJKFont1 Serif HK Supplement",
                    flavor,
                )
                stamp(f)
                p = save_font(
                    f, folder / foldername / weight / (f["name"].getDebugName(6) + "." + ext)
                )
                h = hb.Font(hb.Face(p.read_bytes()))
                assert set(h.face.unicodes) == cps
                for cp in cps:
                    gid = h.get_nominal_glyph(cp)
                    assert gid and h.get_glyph_extents(gid).width > 0
                paths.append(p)
            collect(paths, folder / "OTC" / (foldername + "-" + weight + ".ttc"))
            all_paths.extend(paths)
        if flavor == "static":
            collect(all_paths, folder / "SuperOTC" / "SerifHK-Supplement-AllWeights.ttc")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    for mode in ("build", "study"):
        b = sub.add_parser(mode)
        b.add_argument("recipes", type=Path)
        b.add_argument("out", type=Path)
    a = sub.add_parser("append")
    a.add_argument("original", type=Path)
    a.add_argument("out", type=Path)
    a.add_argument("parts", type=Path, nargs="+")
    args = p.parse_args()
    if args.mode in ("build", "study"):
        build(args.recipes, args.out, study=args.mode == "study")
    else:
        print("OFF5 additions", append_off5(args.original, args.parts, args.out))
