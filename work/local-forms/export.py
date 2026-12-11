"""Export additions only after replaying local evidence against the screened outlines."""

import argparse
from collections import Counter
import csv
import functools
from pathlib import Path
import sys

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from local_drawing import (
    WORK,
    Native,
    REGIONS,
    STYLES,
    WEIGHTS,
    BOX_TOL,
    MIN_MATCH,
    CONTEXT_TOL,
    difference,
    split,
    source_structures,
    shape,
    LANG,
)
from artwork import at, factor
from fonts import make_growth, save_font, naming, subfont
from multipart import partition, collect

sys.path.insert(0, str(WORK / "regular/release"))
from build_off5 import convert
from variable import web_collection

VERSION = "0.108"


def stamp(font, version=VERSION):
    font["head"].fontRevision = float(version)
    names = font["name"]
    ps = names.getDebugName(6)
    for rec in list(names.names):
        if rec.nameID in (3, 5):
            names.setName(
                f"Version {version}" if rec.nameID == 5 else f"{version};{ps}",
                rec.nameID,
                rec.platformID,
                rec.platEncID,
                rec.langID,
            )


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def check_trial(path, pairs):
    with TTFont(path) as f:
        for idx in (0, 1):
            axis = f["fvar"].axes[0]
            layer = f.getGlyphSet(location={"wght": axis.maxValue if idx else axis.minValue})
            for cp in pairs.keys() & f.getBestCmap().keys():
                g, dx = layer[f.getBestCmap()[cp]]._getGlyphAndOffset()
                pts, ends, flags = g.getCoordinates(f["glyf"])
                ref = pairs[cp][idx]
                if (
                    [(x + dx, y) for x, y in pts] != list(ref.coordinates)
                    or list(ends) != ref.endPtsOfContours
                    or [n & 1 for n in flags] != list(ref.flags)
                ):
                    raise ValueError(f"Screened outline changed for U+{cp:X}")


def export(inputs, folder, out, style, region, android=False, *, verified_repairs=None):
    repairing = verified_repairs is not None
    family_suffix = "Local Corrections" if repairing else "Local Forms"
    version = "0.109" if repairing else VERSION
    local, forms, secondary = source_structures(inputs)
    native = Native(style, region)

    @functools.lru_cache(maxsize=None)
    def host(cp, side):
        choices = local[region].get(cp, set())
        if len(choices) != 1:
            raise ValueError(f"No unique structural source for {cp:X} in {region}")
        form = next(iter(choices))
        assert form in secondary.get(cp, ())
        gid = shape(native.hb, cp, LANG[region])
        return split(native.ft, cp, gid, form, native.edition)[side]

    records = {r["target"]: r for r in read(folder / f"{style}-{region}.tsv")}
    output = {}
    receipts = []
    for review in read(folder / "review.tsv"):
        if (review["style"], review["region"]) != native.edition:
            raise ValueError("Wrong edition")
        if review["status"] not in ("regional analogy", "local-source comparison") or review[
            "previous_mapping"
        ] != ("present" if repairing else "missing"):
            continue
        if repairing and (
            review["target"] not in verified_repairs
            or review["status"] != "local-source comparison"
        ):
            continue
        r = records[review["target"]]
        form = r["structure"]
        cp = int(r["target"][2:], 16)
        if r["status"] != "regional analogy" or cp in native.cmap or forms[cp] != {form}:
            raise ValueError("Ineligible target")
        donors = []
        for i, k in enumerate(("first", "second")):
            p, q = [host(int(r[k + "_" + suffix][2:], 16), i) for suffix in ("host", "parallel")]
            if (
                p.ids[0] != form[0]
                or q.ids[0] != form[0]
                or p.ids[i + 1] != form[i + 1]
                or q.ids[i + 1] != form[i + 1]
                or p.ids == q.ids
                or p.gid == q.gid
                or p.distance(q) > 1 - MIN_MATCH
                or difference(p.box, q.box) > BOX_TOL
            ):
                raise ValueError(f'Unsupported {k} component of {r["target"]}')
            if list(p.contours) != list(map(int, r[k + "_contours"].split(","))) or p.cut != int(
                r[k + "_gap_cut"]
            ):
                raise ValueError("Component trace changed")
            donors.append((p, q))
        four = [x for pair in donors for x in pair]
        assert len({x.cp for x in four}) == 4 and all(x.cp != cp and x.ids != form for x in four)
        p, q = donors[0][0], donors[1][0]
        if max(difference(p.neighbour, q.box), difference(q.neighbour, p.box)) > CONTEXT_TOL:
            raise ValueError("Local context mismatch")
        output[cp] = native.assemble(p, q)
        assert output[cp]
        receipts.append({**r, **review})
    if repairing and verified_repairs != {f"U+{cp:X}" for cp in output}:
        raise ValueError("A verified repair lacks eligible local source records")
    trial_paths = list(folder.glob("*.ttf"))
    verified = set()
    for path in trial_paths:
        codes = set(hb.Face(path.read_bytes()).unicodes) & output.keys()
        if verified & codes:
            raise ValueError("Duplicate screened glyph")
        verified.update(codes)
        check_trial(path, output)
    if verified != output.keys():
        raise ValueError("Missing screened glyph")
    out.mkdir(parents=True, exist_ok=True)
    if not receipts:
        return
    with (out / f"{style}-{region}-sources.tsv").open("w") as f:
        w = csv.DictWriter(f, list(receipts[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(receipts)
    paths = {}
    for part, cps in partition(output):
        pairs = {cp: output[cp] for cp in cps}
        for flavor, weight, group, suffix in [
            ("TTF", "Regular", "Variable-TTF", "ttf"),
            ("OTF", "Regular", "Variable-CFF2", "otf"),
        ] + [("static", w, "OTF", "otf") for w in WEIGHTS[style]]:
            font = make_growth(
                native,
                style,
                region,
                weight,
                part,
                pairs,
                {},
                f"CJKFont1 {style} {region} {family_suffix}",
                flavor,
            )
            stamp(font, version)
            ps = font["name"].getDebugName(6)
            path = save_font(font, out / group / weight / (ps + "." + suffix))
            rendered = hb.Font(hb.Face(path.read_bytes()))
            assert set(rendered.face.unicodes) == cps
            for value in (
                WEIGHTS[style].values() if flavor != "static" else [WEIGHTS[style][weight]]
            ):
                rendered.set_variations({"wght": value})
                for cp in cps:
                    gid = rendered.get_nominal_glyph(cp)
                    assert (
                        gid
                        and shape(rendered, cp, LANG[region])
                        == shape(rendered, cp, LANG[region], True)
                        == gid
                        and rendered.get_glyph_extents(gid).width > 0
                    )
            paths.setdefault((group, weight), []).append(path)
    for (group, weight), files in paths.items():
        collect(files, out / "OTC" / f"{group}-{weight}.ttc")
    collect(
        [p for (group, _), files in paths.items() if group == "OTF" for p in files],
        out / "SuperOTC" / f"{style}-{region}.ttc",
    )
    # All new glyphs in each region share one ordinary or OFF5 face at each weight.
    for weight in WEIGHTS[style]:
        f = make_growth(
            native,
            style,
            region,
            weight,
            0,
            output,
            {},
            f"CJKFont1 {style} {region} Supplemental OFF5",
            "static",
        )
        naming(f, f"CJKFont1 {style} {region} {family_suffix} OFF5", weight)
        stamp(f, version)
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp:
            path = save_font(f, Path(tmp) / "source.otf")
            target = out / "OFF5" / f"{style}-{region}-{weight}-OFF5.ttf"
            target.parent.mkdir(exist_ok=True)
            convert(path, target)
            assert set(hb.Face(target.read_bytes()).unicodes) == output.keys()
    if android and style != "SansMono":
        with TemporaryDirectory() as tmp:
            parts = []
            for path in paths["Variable-TTF", "Regular"]:
                face = hb.Face(path.read_bytes())
                narrowed = subfont(face, face.unicodes, axis=(400, 900, 400))
                parts.append(save_font(narrowed, Path(tmp) / path.name))
                narrowed.close()
            web_collection(parts, out / "Android" / f"{style}-{region}-400-900.ttf.ttc")
    print("Verified", family_suffix, style, region, len(output), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("inputs", "folder", "out"):
        p.add_argument(n, type=Path)
    p.add_argument("style", choices=STYLES)
    p.add_argument("region", choices=REGIONS)
    p.add_argument("--android", action="store_true")
    export(**vars(p.parse_args()))
