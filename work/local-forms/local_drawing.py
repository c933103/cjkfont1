"""Construct two-part outline candidates from exemplars in the specified regional face."""

import argparse
from collections import defaultdict
import csv
import ctypes
from dataclasses import dataclass
from functools import lru_cache
import hashlib
from pathlib import Path
import re
import sys

import freetype as ft
import numpy as np
from scipy.ndimage import maximum_filter, label
from scipy.spatial import cKDTree
from PIL import Image
from fontTools.misc.roundTools import otRound
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from array import array
import uharfbuzz as hb

WORK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(WORK / "noto-regions"), str(WORK.parent / "tools")]
from artwork import STYLES, REGIONS, WEIGHTS, variable_path, at, factor
from fonts import make_growth, save_font
from check_glyph_identity import ids, PRIMARY, SECONDARY
from masters import LANG, shape
from multipart import partition

SOURCES = dict(zip(REGIONS, ("J", "K", "G", "T", "H")))
FIELD = (
    "target",
    "structure",
    "local_ids",
    "status",
    "first_host",
    "first_parallel",
    "second_host",
    "second_parallel",
    "first_contours",
    "second_contours",
    "first_gap_cut",
    "second_gap_cut",
    "first_other_component",
    "second_other_component",
)
# Each operand must recur at the same position with a different neighbour.
# Limits are design units (1/1000 em), except the 32x32 whole-em mask comparison.
BOX_TOL = 55
CONTEXT_TOL = 65
MIN_MATCH = 0.86


def source_structures(inputs):
    raw = (inputs / "IDS.TXT").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PRIMARY:
        raise ValueError("Wrong primary IDS snapshot")
    local = defaultdict(lambda: defaultdict(set))
    all_forms = defaultdict(set)
    for line in raw.decode("utf-8-sig").splitlines():
        if not line.startswith("U+"):
            continue
        cp, _, *fields = line.split("\t")
        cp = int(cp[2:], 16)
        for field in fields:
            m = re.fullmatch(r"\^(.+)\$(?:\(([^)]+)\))?", field)
            if not m:
                continue
            form, tags = m.groups()
            all_forms[cp].add(form)
            for region, tag in SOURCES.items():
                if tag in (tags or ""):
                    local[region][cp].add(form)
    return local, all_forms, ids(inputs / "cjkvi-ids.txt", SECONDARY, False)


def bounds(boxes):
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def difference(a, b):
    return max(abs(x - y) for x, y in zip(a, b))


@dataclass
class Piece:
    edition: tuple
    cp: int
    gid: int
    ids: str
    side: int
    cut: int
    contours: tuple
    box: tuple
    neighbour: tuple
    ink: int
    halo: int
    holes: int
    islands: int

    def distance(self, other):
        if (self.holes, self.islands) != (other.holes, other.islands):
            return 1.0
        return 1 - min(
            (self.ink & other.halo).bit_count() / self.ink.bit_count(),
            (other.ink & self.halo).bit_count() / other.ink.bit_count(),
        )


def seams(face, gid, form):
    face.load_glyph(gid, ft.FT_LOAD_NO_SCALE | ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    outline = face.glyph.outline
    points = outline.points
    ends = outline.contours
    boxes = []
    start = 0
    for end in ends:
        xs, ys = zip(*points[start : end + 1])
        boxes.append((min(xs), min(ys), max(xs), max(ys)))
        start = end + 1
    vertical = form[0] == "⿱"
    spans = [(-b[3], -b[1]) if vertical else (b[0], b[2]) for b in boxes]
    if len(spans) < 2:
        return (), boxes, spans
    spans_sorted = sorted(spans)
    edge = spans_sorted[0][1]
    cuts = []
    for lo, hi in spans_sorted[1:]:
        cut = (edge + lo) // 2
        centre = -cut + 880 if vertical else cut
        if lo - edge >= 12 and 165 <= centre <= 835:
            cuts.append(cut)
        edge = max(edge, hi)
    return cuts, boxes, spans


def split(face, cp, gid, form, edition):
    cuts, boxes, spans = seams(face, gid, form)
    if len(cuts) != 1:
        return ()
    cut = cuts[0]
    vertical = form[0] == "⿱"
    indices = [
        tuple(i for i, b in enumerate(spans) if b[1] <= cut),
        tuple(i for i, b in enumerate(spans) if b[0] >= cut),
    ]
    if not all(indices):
        return ()
    boxes = [bounds([boxes[i] for i in ix]) for ix in indices]
    if any(b[2] - b[0] < 130 or b[3] - b[1] < 130 for b in boxes):
        return ()
    face.set_pixel_sizes(0, 96)
    face.load_glyph(gid, ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    bm = face.glyph.bitmap
    # Compare forms at their native scale and location on the em.
    im = Image.new("L", (96, 96))
    raw = ctypes.string_at(bm._FT_Bitmap.buffer, bm.pitch * bm.rows)
    pix = Image.frombytes("L", (bm.width, bm.rows), raw, "raw", "L", bm.pitch)
    im.paste(pix, (face.glyph.bitmap_left, 85 - face.glyph.bitmap_top))
    native = np.asarray(im)
    line = round(85 + cut * 96 / 1000 if vertical else cut * 96 / 1000)
    result = []
    for i in range(2):
        view = native.copy()
        view_axis = view if vertical else view.T
        if i == 0:
            view_axis[line:] = 0
        else:
            view_axis[:line] = 0
        bg, _ = label(np.pad(view < 128, 1, constant_values=True))
        holes = sum(k >= 6 for k in np.bincount(bg.ravel())[2:])
        mask = np.asarray(Image.fromarray(view).resize((32, 32), Image.Resampling.BOX)) > 88
        ink = int.from_bytes(np.packbits(mask).tobytes(), "little")
        if not ink:
            return ()
        halo = int.from_bytes(np.packbits(maximum_filter(mask, 3)).tobytes(), "little")
        fg, _ = label(view >= 128, structure=np.ones((3, 3)))
        islands = sum(k >= 6 for k in np.bincount(fg.ravel())[1:])
        result.append(
            Piece(
                edition,
                cp,
                gid,
                form,
                i,
                cut,
                indices[i],
                boxes[i],
                boxes[1 - i],
                ink,
                halo,
                int(holes),
                int(islands),
            )
        )
    return result


class Native:
    def __init__(self, style, region):
        self.edition = (style, region)
        path = variable_path(style, region)
        self.font = TTFont(path, recalcTimestamp=False)
        self.axis = self.font["fvar"].axes[0]
        self.hb = hb.Font(hb.Face(path.read_bytes()))
        self.ft = ft.Face(str(path))
        self.ft.set_var_design_coords([400])
        self.cmap = self.font.getBestCmap()
        self.verified_gids = {}
        self.layers = {
            w: self.font.getGlyphSet(location={"wght": w})
            for w in (self.axis.minValue, self.axis.maxValue)
        }

    @lru_cache(maxsize=2048)
    def coordinates(self, gid, w):
        layer = self.layers[w][self.font.getGlyphName(gid)]
        glyph, offset = layer._getGlyphAndOffset()
        xy, ends, flags = glyph.getCoordinates(self.font["glyf"])
        return [(otRound(x + offset), otRound(y)) for x, y in xy], ends, flags

    def assemble(self, first, second, *, interlocking=False):
        if any(p.edition != self.edition or p.side != i for i, p in enumerate((first, second))):
            raise ValueError("Component comes from another edition or position")
        for piece in (first, second):
            if piece.cp not in self.verified_gids:
                self.verified_gids[piece.cp] = shape(self.hb, piece.cp, LANG[self.edition[1]])
            if not piece.gid or self.verified_gids[piece.cp] != piece.gid:
                raise ValueError("Donor glyph does not match destination shaping")
        if first.ids[0] != second.ids[0]:
            raise ValueError("Different layout")
        glyphs = []
        for w in self.layers:
            pts = []
            ends = []
            flags = array("B")
            ext = []
            for p in (first, second):
                xy, ep, fl = self.coordinates(p.gid, w)
                start = len(pts)
                for i in p.contours:
                    a = ep[i - 1] + 1 if i else 0
                    b = ep[i] + 1
                    pts.extend(xy[a:b])
                    flags.extend(f & 1 for f in fl[a:b])
                    ends.append(len(pts) - 1)
                xs, ys = zip(*pts[start:])
                ext.append((min(xs), min(ys), max(xs), max(ys)))
            a, b = ext
            gap = a[1] - b[3] if first.ids[0] == "⿱" else b[0] - a[2]
            if gap < (-180 if interlocking else 8) or gap > 115:
                return None
            g = Glyph()
            g.coordinates = GlyphCoordinates(pts)
            g.numberOfContours = len(ends)
            g.endPtsOfContours = ends
            g.flags = flags
            g.program = Program()
            g.program.fromBytecode([])
            g.recalcBounds(None)
            glyphs.append(g)
        if (
            glyphs[0].endPtsOfContours != glyphs[1].endPtsOfContours
            or glyphs[0].flags != glyphs[1].flags
        ):
            raise ValueError("Incompatible native variable contours")
        return tuple(glyphs)


def build_bank(native, local, secondary, wanted=None, *, splitter=split):
    bank = defaultdict(list)
    for cp, forms in sorted(local.items()):
        if len(forms) != 1 or cp not in native.cmap:
            continue
        form = next(iter(forms))
        if len(form) != 3 or form[0] not in "⿰⿱" or form not in secondary.get(cp, ()):
            continue
        if wanted is not None and not any(
            (form[0], i, c) in wanted for i, c in enumerate(form[1:])
        ):
            continue
        # Shaping the source character catches localized substitutions even within a named face.
        gid = shape(native.hb, cp, LANG[native.edition[1]])
        if not gid:
            continue
        for p in splitter(native.ft, cp, gid, form, native.edition):
            key = (form[0], p.side, form[p.side + 1])
            if wanted is None or key in wanted:
                bank[key].append(p)
    return bank


def corroborated(bank, excluded=frozenset(), wanted=None):
    results = {}
    for role, pieces in bank.items():
        if wanted is not None and role not in wanted:
            continue
        pieces = [p for p in pieces if p.cp not in excluded]
        if len(pieces) < 2:
            continue
        # The supremum norm is exactly the previous four-edge tolerance.
        boxes = [p.box for p in pieces]
        nearby = cKDTree(boxes).query_ball_point(boxes, BOX_TOL, p=np.inf)
        matches = []
        for p, neighbours in zip(pieces, nearby):
            alt = []
            for index in neighbours:
                q = pieces[index]
                if p.gid == q.gid or q.ids == p.ids:
                    continue
                d = p.distance(q)
                if d <= 1 - MIN_MATCH:
                    alt.append((d, difference(p.box, q.box), q.cp, q))
            if alt:
                cost, bd, _, q = min(alt)
                matches.append((cost, bd, p.cp, p, q))
        # Retain different native placements for narrow and wide contexts.
        seen = set()
        kept = []
        for _, _, _, p, q in sorted(matches, key=lambda r: r[:3]):
            token = (
                tuple(v // 32 for v in p.box),
                tuple(v // 48 for v in p.neighbour),
                p.holes,
                p.ink,
            )
            if token not in seen:
                kept.append((p, q))
                seen.add(token)
        results[role] = kept
    return results


def compatible(a, b):
    # Skip the Cartesian product for common components such as the water radical.
    if len(a) * len(b) < 64:
        for p, p2 in a:
            for q, q2 in b:
                error = max(difference(p.neighbour, q.box), difference(q.neighbour, p.box))
                if error <= CONTEXT_TOL:
                    yield error, p, p2, q, q2
        return
    index = cKDTree([q.box + q.neighbour for q, _ in b])
    matches = index.query_ball_point([p.neighbour + p.box for p, _ in a], CONTEXT_TOL, p=np.inf)
    for (p, p2), indices in zip(a, matches):
        for i in indices:
            q, q2 = b[i]
            yield max(difference(p.neighbour, q.box), difference(q.neighbour, p.box)), p, p2, q, q2


def choose(native, form, roles, cp):
    a, b = (roles.get((form[0], i, c), []) for i, c in enumerate(form[1:]))
    if not a or not b:
        return "no corroborating local pair", None
    opts = []
    for error, p, p2, q, q2 in compatible(a, b):
        hosts = (p, p2, q, q2)
        if len({x.cp for x in hosts}) != 4 or any(x.cp == cp or x.ids == form for x in hosts):
            continue
        opts.append(
            (error, difference(p.box, p2.box) + difference(q.box, q2.box), p.cp, q.cp, p, p2, q, q2)
        )
    if not opts:
        return "local contexts or variable fit disagree", None
    best = min(x[0] for x in opts)
    signatures = {
        (p.holes, p.islands, q.holes, q.islands)
        for err, _, _, _, p, _, q, _ in opts
        if err <= best + 15
    }
    if len(signatures) > 1:
        return "competing local stroke structures", None
    for _, _, _, _, p, p2, q, q2 in sorted(opts, key=lambda r: r[:4]):
        pair = native.assemble(p, q)
        if pair:
            return "regional analogy", (p, p2, q, q2, pair)
    return "local contexts or variable fit disagree", None


def read_targets():
    result = {}
    files = [
        WORK / "noto-regions/recipes.tsv",
        WORK / "hk-growth/recipes.tsv",
        WORK / "coverage/hk-serif.tsv",
    ]
    extra = Path(__file__).with_name("targets.tsv")
    if extra.is_file():
        files.append(extra)
    for file in files:
        with file.open() as f:
            for row in csv.DictReader(f, delimiter="\t"):
                cp = int(row["target"], 16)
                form = row.get("axis", "⿰") + row["components"]
                if result.setdefault(cp, form) != form:
                    raise ValueError(f"Conflicting identity {cp:X}")
    return result


def run(style, region, inputs, out, cache=None, *, prepared=None):
    if prepared is None:
        local, all_forms, secondary = source_structures(inputs)
        native = Native(style, region)
    else:
        native, (local, all_forms, secondary) = prepared
    targets = read_targets()
    wanted = {(form[0], i, c) for form in targets.values() for i, c in enumerate(form[1:])}
    if cache is None:
        pieces = build_bank(native, local[region], secondary, wanted)
    else:
        from component_index import indexed

        pieces = indexed(cache, native, local[region], secondary)
    bank = corroborated(pieces, wanted=wanted)
    accepted = {}
    out.mkdir(exist_ok=True, parents=True)
    with (out / f"{style}-{region}.tsv").open("w") as f:
        writer = csv.DictWriter(f, FIELD, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for cp, form in sorted(targets.items()):
            local_ids = local[region].get(cp, set())
            row = dict(target=f"U+{cp:X}", structure=form, local_ids=" ".join(sorted(local_ids)))
            if cp in native.cmap:
                row["status"] = "already native"
            elif local_ids and local_ids != {form}:
                row["status"] = "regional structure differs"
            elif all_forms.get(cp) != {form}:
                row["status"] = "ambiguous target"
            else:
                row["status"], drawing = choose(native, form, bank, cp)
                if drawing:
                    p, p2, q, q2, accepted[cp] = drawing
                    for key, x, y in [("first", p, p2), ("second", q, q2)]:
                        row.update(
                            {
                                key + "_host": f"U+{x.cp:X}",
                                key + "_parallel": f"U+{y.cp:X}",
                                key + "_contours": ",".join(map(str, x.contours)),
                                key + "_gap_cut": x.cut,
                                key + "_other_component": x.ids[2 - x.side],
                            }
                        )
            writer.writerow(row)
    for part, cps in partition(accepted):
        shapes = {cp: accepted[cp] for cp in cps}
        font = make_growth(
            native,
            style,
            region,
            "Regular",
            part,
            shapes,
            {},
            f"CJKFont1 {style} {region} Local Study",
            "TTF",
        )
        path = save_font(font, out / (font["name"].getDebugName(6) + ".ttf"))
        # Check compiled points, contour ends and flags at the endpoints.
        with TTFont(path) as built:
            for w in native.layers:
                layer = built.getGlyphSet(location={"wght": w})
                for cp, pair in shapes.items():
                    g, dx = layer[built.getBestCmap()[cp]]._getGlyphAndOffset()
                    xy, ep, fl = g.getCoordinates(built["glyf"])
                    expected = pair[int(w == native.axis.maxValue)]
                    assert (
                        [(x + dx, y) for x, y in xy] == list(expected.coordinates)
                        and list(ep) == list(expected.endPtsOfContours)
                        and [v & 1 for v in fl] == list(expected.flags)
                    )
    print(style, region, "local constructions", len(accepted), "of", len(targets), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("style", choices=STYLES)
    p.add_argument("region", choices=REGIONS)
    for name in ("inputs", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--cache", type=Path)
    run(**vars(p.parse_args()))
