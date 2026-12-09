"""Compare each candidate in all fifteen original regional families with its character witness."""

from pathlib import Path
from argparse import ArgumentParser
import csv, sys, tempfile
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib.tables._g_l_y_f import Glyph
from PIL import Image
from artwork import Master, REGIONS, STYLES, at, factor, mappings, HERE

sys.path.insert(0, str(HERE.parent / "coverage"))
from select_serif import bitmap, SIZE
from confirm_serif import score
from discover import FIELDS
import freetype
import numpy as np
from scipy.ndimage import maximum_filter


def trial(path, drawings):
    fb = FontBuilder(1000, isTTF=True)
    keys = {cp: f"u{cp:X}" for cp in drawings}
    fb.setupGlyphOrder([".notdef", *keys.values()])
    fb.setupCharacterMap(keys)
    fb.setupGlyf({".notdef": Glyph(), **{keys[cp]: g for cp, g in drawings.items()}})
    fb.setupHorizontalMetrics(
        {
            s: (1000, 0 if s == ".notdef" else fb.font["glyf"][s].xMin)
            for s in fb.font.getGlyphOrder()
        }
    )
    fb.setupHorizontalHeader(ascent=880, descent=-120)
    fb.setupNameTable({"familyName": "Drawing trial", "styleName": "Regular"})
    fb.setupOS2()
    fb.setupPost()
    fb.save(path)


def similarity(x, y):
    mask = x > 65
    other = y > 65
    if not mask.any() or not other.any():
        return 0
    return min(
        (mask & maximum_filter(other, 5)).sum() / mask.sum(),
        (other & maximum_filter(mask, 5)).sum() / other.sum(),
    )


def main():
    ap = ArgumentParser(description=__doc__)
    for k in ("candidates", "reference", "out", "audit"):
        ap.add_argument(k, type=Path)
    a = ap.parse_args()
    rows = mappings(a.candidates)
    ref = freetype.Face(str(a.reference))
    ref.set_pixel_sizes(0, SIZE)
    refimgs = {int(r["target"], 16): bitmap(ref, int(r["target"], 16)) for r in rows}
    accepted = {}
    checks = {}
    with tempfile.TemporaryDirectory() as folder:
        for style in STYLES:
            m = Master(style)
            for region in REGIONS:
                out = {}
                structures = {}
                for r in rows:
                    cp = int(r["target"], 16)
                    if cp in m.maps[region]:
                        continue
                    pair = m.shape(r, region)
                    if pair:
                        out[cp] = at(pair, factor(m.font, 400))
                        structures[cp] = r["axis"]
                fp = Path(folder) / (style + region + ".ttf")
                trial(fp, out)
                face = freetype.Face(str(fp))
                face.set_pixel_sizes(0, SIZE)
                valid = set()
                for cp in out:
                    pic = bitmap(face, cp)
                    w = refimgs[cp]
                    r = next(row for row in rows if int(row["target"], 16) == cp)
                    if r["axis"] == "⿱":
                        pic = pic.T
                        w = w.T
                    b1 = list(map(int, r["first_box"].split()))
                    b2 = list(map(int, r["second_box"].split()))
                    cut = round(
                        (85 - (b1[1] + b2[3]) * SIZE / 2000)
                        if r["axis"] == "⿱"
                        else (b1[2] + b2[0]) * SIZE / 2000
                    )
                    x = similarity(pic, w)
                    parts = min(
                        similarity(pic[:, :cut], w[:, :cut]), similarity(pic[:, cut:], w[:, cut:])
                    )
                    if x >= (0.92 if style == "Serif" else 0.84) and parts >= (
                        0.87 if style == "Serif" else 0.79
                    ):
                        valid.add(cp)
                        checks[cp, style, region] = (x, parts)
                print(style, region, len(out), len(valid), flush=True)
                accepted[style, region] = valid
            m.contours.cache_clear()
        # The Serif reference supplies an independent structure check. Each native
        # face also needs its own geometry and raster result.
        serif = set.union(*(accepted["Serif", r] for r in REGIONS))
        for (s, r), values in accepted.items():
            if s != "Serif":
                accepted[s, r] = {
                    cp
                    for cp in values
                    if cp in serif or (checks[cp, s, r][0] >= 0.94 and checks[cp, s, r][1] >= 0.90)
                }
        keep = set.union(*accepted.values())
        with a.out.open("w") as f:
            wr = csv.DictWriter(
                f, fieldnames=FIELDS + ["faces"], delimiter="\t", lineterminator="\n"
            )
            wr.writeheader()
            for row in rows:
                cp = int(row["target"], 16)
                if cp in keep:
                    wr.writerow(
                        dict(
                            row,
                            faces=" ".join(
                                s + "-" + r for (s, r), cps in accepted.items() if cp in cps
                            ),
                        )
                    )
        with a.audit.open("w") as f:
            wr = csv.writer(f, delimiter="\t", lineterminator="\n")
            wr.writerow(["target", "minimum_whole", "minimum_component"])
            for cp in sorted(keep):
                scores = [checks[cp, *key] for key, cps in accepted.items() if cp in cps]
                wr.writerow(
                    [
                        f"{cp:X}",
                        f"{min(v[0] for v in scores):.4f}",
                        f"{min(v[1] for v in scores):.4f}",
                    ]
                )
        print(
            "Union",
            len(keep),
            "shared by all",
            len(set.intersection(*accepted.values())),
            flush=True,
        )


if __name__ == "__main__":
    main()
