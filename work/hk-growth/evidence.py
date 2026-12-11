"""Screen HK Serif components against the official Song table and independent character images."""

import csv
import ctypes
import hashlib
import io
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import freetype as ft
import numpy as np
import pymupdf
from PIL import Image
from scipy.ndimage import label, maximum_filter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(HERE.parent / "noto-regions")]
from check_glyph_identity import ids, PRIMARY, SECONDARY
from discover import structures

N = 96
ASC = 85
BABEL = "d8bb747b3fdccd84a60bd0aa56bb90937270d0bd15f1101cd8f2a5a3709dd0a3"
SONG = "ee32239c7e98029ec683387eb63eac8ba0b61469b6c17d8856ede76ba0f51033"
FIELDS = "target axis components first first_cut first_box first_page first_match second second_cut second_box second_page second_match reference_match".split()


def checked(path, sha):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != sha:
            raise ValueError(f"Unexpected reference revision: {path}")


def bitmap(face, value, gid=False):
    face.set_pixel_sizes(0, N)
    face.load_glyph(
        value if gid else face.get_char_index(value),
        ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP,
    )
    g = face.glyph
    b = g.bitmap
    out = np.zeros((N, N), dtype=np.uint8)
    if b.rows and b.width:
        a = np.frombuffer(
            ctypes.string_at(b._FT_Bitmap.buffer, b.rows * b.pitch), dtype=np.uint8
        ).reshape(b.rows, b.pitch)[:, : b.width]
        x, y = g.bitmap_left, ASC - g.bitmap_top
        x0, y0, x1, y1 = max(0, x), max(0, y), min(N, x + b.width), min(N, y + b.rows)
        if x0 < x1 and y0 < y1:
            out[y0:y1, x0:x1] = a[y0 - y : y1 - y, x0 - x : x1 - x]
    return out


class SongTable:
    """The page text trace supplies the actual glyph index used for each printed cell."""

    def __init__(self, pdf):
        checked(pdf, SONG)
        self.entries = {}
        self.doc = pymupdf.open(pdf)
        for page in self.doc.pages(173, 323):
            for span in page.get_texttrace():
                if "HKNewStdSong" in span["font"] and 15 < span["size"] < 17:
                    for cp, gid, origin, _ in span["chars"]:
                        x, y = origin
                        self.entries[cp] = (x, y, page.number + 1, span["size"])
        assert len(self.entries) == 17664

    @lru_cache(maxsize=2)
    def page_image(self, number):
        pix = self.doc[number - 1].get_pixmap(
            matrix=pymupdf.Matrix(6, 6), colorspace=pymupdf.csGRAY, alpha=False
        )
        return Image.frombytes("L", (pix.width, pix.height), pix.samples)

    def image(self, cp):
        x, y, page, em = self.entries[cp]
        top = y - 0.80 * em
        crop = self.page_image(page).crop(tuple(round(v * 6) for v in (x, top, x + em, top + em)))
        return 255 - np.asarray(crop.resize((N, N), Image.Resampling.BOX))


def descriptor(image):
    y, x = np.where(image > 96)
    if len(y) < 10:
        return None
    x0, y0, x1, y1 = x.min(), y.min(), x.max() + 1, y.max() + 1
    mask = (
        np.array(Image.fromarray(image[y0:y1, x0:x1]).resize((40, 52), Image.Resampling.BOX)) > 106
    )
    if not mask.any():
        return None
    return (int(x0), int(y0), int(x1), int(y1)), mask, maximum_filter(mask, 3), int(mask.sum())


def accord(a, b):
    return min(np.count_nonzero(a[1] & b[2]) / a[3], np.count_nonzero(b[1] & a[2]) / b[3])


def zones(image):
    blank = np.max(image, axis=0) < 24
    runs = np.flatnonzero(np.diff(np.r_[False, blank, False].astype(int))).reshape(-1, 2)
    for a, b in runs:
        cut = int((a + b) // 2)
        if not 15 <= cut <= 80:
            continue
        two = descriptor(image[:, :cut]), descriptor(image[:, cut:])
        if None is two[0] or None is two[1]:
            continue
        box, mask, halo, area = two[1]
        yield cut, two[0], ((box[0] + cut, box[1], box[2] + cut, box[3]), mask, halo, area)


def divisions(im):
    yield from zones(im)
    # A projecting stroke may cross the split coordinate without touching the other component.
    labels, n = label(im > 74, structure=np.ones((3, 3)))
    if n < 2:
        return
    y, x = np.nonzero(labels)
    names = labels[y, x]
    mass = np.bincount(names, minlength=n + 1)
    order = (
        np.argsort((np.bincount(names, weights=x, minlength=n + 1) / np.maximum(mass, 1))[1:]) + 1
    )
    centers = [np.mean(x[names == g]) for g in order]
    splits = sorted(
        (
            (hi - lo, i + 1, (lo + hi) / 2)
            for i, (lo, hi) in enumerate(zip(centers, centers[1:]))
            if 15 <= (lo + hi) / 2 <= 80 and hi - lo > 3
        ),
        reverse=True,
    )
    for _, i, cut in splits[:4]:
        l = np.isin(labels, order[:i])
        r = (labels != 0) & ~l
        a = descriptor(np.where(l, im, 0))
        b = descriptor(np.where(r, im, 0))
        if a and b and a[0][0] < b[0][0] and a[0][2] < b[0][2]:
            yield int(round(cut)), a, b


def vecbox(d, vertical):
    x, y, r, b = d[0]
    if vertical:
        x, y, r, b = y, x, b, r
    return " ".join(str(round(v * 1000 / N)) for v in (x, ASC - b, r, ASC - y))


def contour_cut(cut, v):
    return round((ASC - cut if v else cut) * 1000 / N)


def rank(pool, part):
    choices = []
    x, y, r, b = part[0]
    for cp, cut, d, page, local in pool:
        x0, y0, x1, y1 = d[0]
        if not (0.80 <= (r - x) / (x1 - x0) <= 1.25 and 0.80 <= (b - y) / (y1 - y0) <= 1.25):
            continue
        score = accord(d, part)
        if score >= 0.92:
            cost = score - 0.0007 * (abs((r - x) - (x1 - x0)) + abs((b - y) - (y1 - y0)))
            choices.append((cost, cp, cut, page, local, score))
    return max(choices) if choices else None


def discover(inputs, previous, dest, chart_db=None):
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    from check_glyph_identity import read_tsv

    source = ROOT / "Serif/OTC/NotoSerifCJK-Regular.ttc"
    native = ft.Face(str(source), index=4)
    checked(inputs / "BabelStoneHan.ttf", BABEL)
    ref = ft.Face(str(inputs / "BabelStoneHan.ttf"))
    with TTFont(inputs / "BabelStoneHan.ttf") as f:
        mapped = set(f.getBestCmap())
    reference_image = lambda cp: bitmap(ref, cp)
    if chart_db is not None:
        from chart_inputs import ChartReference

        chart = ChartReference(chart_db)
        mapped = set(chart.entries)
        reference_image = chart.image
    old = set(hb.Face(previous.read_bytes()).unicodes)
    hk = SongTable(inputs / "ReferenceGlyphs.pdf")
    checked(inputs / "IDS.TXT", PRIMARY)
    primary = structures(inputs / "IDS.TXT")
    secondary = ids(inputs / "cjkvi-ids.txt", SECONDARY, False)
    multiplicity = Counter(primary.values())
    pools = defaultdict(list)
    for cp in sorted(hk.entries.keys() & primary.keys()):
        axis, *cs = primary[cp]
        if not native.get_char_index(cp) or axis + "".join(cs) not in secondary.get(cp, set()):
            continue
        v = axis == "⿱"
        im = bitmap(native, cp)
        witness = hk.image(cp)
        actual = list(divisions(im.T if v else im))
        expected = list(divisions(witness.T if v else witness))
        for cut, a, b in actual:
            for i, d in enumerate((a, b)):
                scores = [accord(d, w[i + 1]) for w in expected if abs(cut - w[0]) <= 7]
                if scores and max(scores) >= 0.94:
                    pools[axis, i, cs[i]].append((cp, cut, d, hk.entries[cp][2], max(scores)))
    print("Reference-indexed donor slots", sum(map(len, pools.values())), flush=True)
    # Limit near-identical shapes so common radicals cannot dominate search time.
    for k, p in pools.items():
        seen = set()
        out = []
        for entry in sorted(p, key=lambda q: -q[-1]):
            key = (*[x // 3 for x in entry[2][0]], np.packbits(entry[2][1]).tobytes())
            if key not in seen:
                seen.add(key)
                out.append(entry)
        pools[k] = out
    found = []
    for cp in sorted((mapped & primary.keys()) - old):
        axis, l, r = primary[cp]
        if (
            not pools[axis, 0, l]
            or not pools[axis, 1, r]
            or multiplicity[axis, l, r] != 1
            or (cp in secondary and axis + l + r not in secondary[cp])
        ):
            continue
        v = axis == "⿱"
        im = reference_image(cp)
        best = None
        for cut, a, b in divisions(im.T if v else im):
            qa = rank(pools[axis, 0, l], a)
            qb = rank(pools[axis, 1, r], b)
            if qa and qb:
                score = min(qa[0], qb[0])
                if best is None or score > best[0]:
                    best = (score, qa, qb, a, b)
        if best is None:
            continue
        score, qa, qb, a, b = best
        row = [f"{cp:X}", axis, l + r]
        for q, d in ((qa, a), (qb, b)):
            row.extend([f"{q[1]:X}", contour_cut(q[2], v), vecbox(d, v), q[3], f"{q[4]:.5f}"])
        found.append(row + [f"{min(qa[-1],qb[-1]):.5f}"])
    with dest.open("w") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(FIELDS)
        w.writerows(found)
    print("New candidates", len(found), flush=True)


if __name__ == "__main__":
    discover(*map(Path, sys.argv[1:]))
