"""Build the HK family's integrated static distributions and optional Android collection."""

import argparse
from itertools import groupby
import io
import json
import re
import shutil
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from release import ROOT, VERSION, append_off5, stamp
from fonts import naming, name_base, save_font, subfont
from multipart import collect
from release_fonts import archive, han, preserve_hk
from variable import web_collection


def part_number(path):
    return int(re.search(r"Part(\d+)-", path.name).group(1))


def merge_parts(old_paths, additions, folder, weight, subset):
    previous = {part_number(p): p for p in old_paths}
    extra = {part_number(p): p for p in additions}
    merged = []
    original = (ROOT / "Serif/OTC/NotoSerifCJK-Regular.ttc").read_bytes()
    for number in sorted(previous.keys() | extra.keys()):
        baseline = previous.get(number)
        new = extra.get(number)
        base_data = baseline.read_bytes() if baseline else None
        extra_data = new.read_bytes() if new else None
        if baseline and new:
            data = preserve_hk(base_data, extra_data, original)
        else:
            data = base_data or extra_data
        with TTFont(io.BytesIO(data), recalcTimestamp=False) as font:
            if not baseline:
                naming(font, f"{name_base('Serif','HK',subset)} Part {number}", weight)
            stamp(font)
            path = save_font(font, folder / (font["name"].getDebugName(6) + ".otf"))
        face = hb.Font(hb.Face(path.read_bytes()))
        expected = set()
        for source in (base_data, extra_data):
            if not source:
                continue
            prior = hb.Font(hb.Face(source))
            shared = set(prior.face.unicodes)
            assert expected.isdisjoint(shared)
            expected.update(shared)
            for cp in shared:
                old_gid = prior.get_nominal_glyph(cp)
                new_gid = face.get_nominal_glyph(cp)
                # Old glyph IDs and all GSUB/UVS references remain stable.
                if source is base_data:
                    assert old_gid == new_gid
                else:
                    assert prior.get_glyph_extents(old_gid) == face.get_glyph_extents(new_gid)
                assert prior.get_glyph_h_advance(old_gid) == face.get_glyph_h_advance(new_gid)
                assert prior.get_glyph_v_advance(old_gid) == face.get_glyph_v_advance(new_gid)
            for sel in prior.face.variation_selectors:
                for cp in prior.face.variation_unicodes(sel):
                    assert prior.get_variation_glyph(cp, sel) == face.get_variation_glyph(cp, sel)
        assert expected == set(face.face.unicodes)
        merged.append(path)
    return merged


def static(weight, old, additions, root, dist):
    root.mkdir(parents=True, exist_ok=True)
    dist.mkdir(parents=True, exist_ok=True)
    extra = sorted((additions / "OTF" / weight).glob("*.otf"))
    assert extra
    for group in ("OTF", "SubsetOTF"):
        old_parts = sorted((old / group / "HK").glob("*.otf"))
        assert old_parts
        merged = merge_parts(old_parts, extra, root / group, weight, group == "SubsetOTF")
        collect(merged, root / "OTC" / f"HK-Serif-{group}-{weight}.ttc")
    old_off5 = next((old / "OFF5").glob("*HK*"))
    wide_path = root / "OFF5" / old_off5.name
    wide_path.parent.mkdir(exist_ok=True)
    added = append_off5(old_off5, extra, wide_path)
    target = han()
    old_coverage = target & set(hb.Face(old_off5.read_bytes()).unicodes)
    new_coverage = target & set(hb.Face(wide_path.read_bytes()).unicodes)
    full = set()
    for part in (root / "OTF").glob("*.otf"):
        full.update(hb.Face(part.read_bytes()).unicodes)
    assert full & target == new_coverage
    assert old_coverage < new_coverage and len(new_coverage - old_coverage) == added
    report = dict(
        weight=weight,
        target=len(target),
        prior=len(old_coverage),
        added=added,
        covered=len(new_coverage),
        missing=len(target - new_coverage),
    )
    missing_ranges = []
    for _, run in groupby(enumerate(sorted(target - new_coverage)), key=lambda i: i[1] - i[0]):
        group = [cp for _, cp in run]
        missing_ranges.append(f"{group[0]:X}..{group[-1]:X}")
    (root / "MISSING-HAN.txt").write_text("\n".join(missing_ranges) + "\n")
    (root / "coverage.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report, flush=True)
    shutil.copyfile(ROOT / "Serif/LICENSE", root / "OFL.txt")
    archive(root, dist / f"CJKFont1-{VERSION}-Serif-HK-{weight}.tar.xz")


def android(additions, work):
    paths = []
    for part in sorted((additions / "Variable-TTF" / "Regular").glob("*.ttf")):
        face = hb.Face(part.read_bytes())
        font = subfont(face, face.unicodes, axis=(400, 900, 400))
        paths.append(save_font(font, work / part.name))
        font.close()
    assert paths
    web_collection(paths, additions / "Android" / "HK-Serif-Supplement-400-900.ttf.ttc")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    s = sub.add_parser("static")
    s.add_argument("weight")
    for name in ("old", "additions", "root", "dist"):
        s.add_argument(name, type=Path)
    a = sub.add_parser("android")
    for name in ("additions", "work"):
        a.add_argument(name, type=Path)
    args = p.parse_args()
    if args.action == "static":
        static(args.weight, args.old, args.additions, args.root, args.dist)
    else:
        android(args.additions, args.work)
