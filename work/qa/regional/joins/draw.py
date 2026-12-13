"""Construct matched variable endpoint outlines using local examples of stroke contact."""

from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace
from functools import lru_cache
from tempfile import TemporaryDirectory
import sys, json
import numpy as np
import freetype as ft
from joins import Native, code, key, raster, overlap, signature, paint, LANG, shape
from assembly import combine
from expand import make_growth, partition, stamp, save_font, check_trial, table
from clearance import groups, check
from study import evaluate
from local_drawing import GlyphCoordinates


def piece(native, cp, gid, indices, form, i):
    return SimpleNamespace(
        cp=cp, gid=gid, edition=native.edition, contours=tuple(indices), ids=form, side=i
    )


def old_parts(native, row):
    return [
        piece(
            native,
            code(row[k]),
            int(row[k + "_gid"]),
            map(int, row[k + "_indices"].split(",")),
            row["structure"],
            i,
        )
        for i, k in enumerate(["source1", "source2"])
    ]


def fitted(sample, span, axis):
    coords = np.array([list(g.coordinates) for g in sample], float)
    x = coords[0, :, axis].copy()
    width = np.ptp(x)
    if not width or not 0.8 <= (span[1] - span[0]) / width <= 1.24:
        return
    # The same point displacement at both masters preserves every weight delta.
    shift = span[0] - x.min() + (x - x.min()) * (span[1] - span[0] - width) / width
    coords[:, :, axis] += shift
    return coords


def blend(template, samples, axis):
    lo = template[0]
    span = (lo.yMin, lo.yMax) if axis else (lo.xMin, lo.xMax)
    a, b = samples
    if any(x.endPtsOfContours != y.endPtsOfContours or x.flags != y.flags for x, y in zip(a, b)):
        return
    x, y = [fitted(p, span, axis) for p in samples]
    if x is None or y is None:
        return
    err = np.abs(x - y)
    if err.max() > 75 or err.mean() > 17:
        return
    return np.rint((x + y) / 2).astype(int)


class Builder:
    def __init__(self, native, bank):
        self.n = native
        self.bank = bank
        self.measured = lru_cache(None)(lambda gid, ix: raster(self.n, gid, ix))
        self.master = lru_cache(4096)(self._master)
        self.options = lru_cache(4096)(self._options)

    def _master(self, cp, gid, ix, f, i):
        return combine(self.n, [piece(self.n, cp, gid, ix, f, i)], [(0, 0)])

    def _options(self, role, cp, gid, ix, form):
        old, mask = self.measured(gid, ix)
        anchors, examples = self.bank[role]
        i = int(role[1])
        # A competing language can identify a disputed treatment, never supply points.
        candidates = {
            p[0]: p
            for p in examples
            if p[2] != gid and p[1] != form and overlap(mask, p[6]) >= 0.48
        }
        if len(candidates) < 2:
            return []
        opposing = {
            x[0]
            for x in anchors
            if x[2] == list(old) and x[0] in candidates and overlap(mask, x[3]) >= 0.60
        }
        if not opposing:
            return []
        donors = defaultdict(list)
        for p in candidates.values():
            donors[tuple(p[5])].append(p)
        result = []
        for sig, subset in donors.items():
            if sig == old or len(subset) < 2 or len(subset) * 2 < len(candidates):
                continue
            # Avoid overcounting aliases and repeated copies of the same construction.
            primary = [v for v in subset if v[0] in opposing]
            for a in sorted(primary, key=lambda z: -overlap(z[6], mask))[:6]:
                for b in sorted(subset, key=lambda z: -overlap(z[6], a[6]))[:12]:
                    if a[1] == b[1] or a[2] == b[2] or overlap(a[6], b[6]) < 0.76:
                        continue
                    if abs(len(a[3]) - len(ix)) > 2:
                        continue
                    rating = (
                        overlap(a[6], b[6])
                        + 0.25 * overlap(mask, a[6])
                        + 0.25 * overlap(mask, b[6])
                    )
                    result.append((-rating, a[0], b[0], a, b, sig, old))
        return sorted(result, key=lambda t: t[:3])

    def propose(self, row):
        f = row["structure"]
        if (
            row["source3_indices"] != "-"
            or len(f) != 3
            or any(row["strip" + str(j)] != "-" for j in [1, 2])
        ):
            return
        old = old_parts(self.n, row)
        moves = [tuple(map(int, row[k].split(","))) for k in ["move1", "move2"]]
        used = {int(row[k + "_gid"]) for k in ("source1", "source2", "witness1", "witness2")}
        for i, p in enumerate(old):
            role = f[0] + str(i) + f[i + 1]
            if role not in self.bank:
                continue
            for _, _, _, a, b, sig, prior in self.options(role, p.cp, p.gid, p.contours, f):
                if {a[2], b[2]} & used or code(row["target"]) in [a[0], b[0]]:
                    continue
                examples = [self.master(v[0], v[2], tuple(v[3]), v[1], i) for v in (a, b)]
                template = self.master(p.cp, p.gid, p.contours, f, i)
                if not all(examples) or not template:
                    continue
                coords = blend(template, examples, int(f[0] == "⿱"))
                if coords is None:
                    continue
                replacement = piece(self.n, a[0], a[2], a[3], a[1], i)
                parts = old.copy()
                parts[i] = replacement
                # Assemble at zero offset before installing the refitted points.
                offsets = moves.copy()
                offsets[i] = (0, 0)
                pair = combine(self.n, parts, offsets)
                if not pair:
                    continue
                for g, points in zip(pair, coords):
                    start = len(g.coordinates) - len(points) if i else 0
                    for j, t in enumerate(points + moves[i]):
                        g.coordinates[start + j] = tuple(map(int, t))
                    g.recalcBounds(None)
                if any(
                    g.xMin < 0 or g.xMax > 1000 or g.yMin < -120 or g.yMax > 880 for g in pair
                ):
                    continue
                out = {
                    k: row[k]
                    for k in (
                        "target",
                        "structure",
                        "method",
                        "source1_indices",
                        "source2_indices",
                        "source3_indices",
                        "move1",
                        "move2",
                    )
                }
                out.update(
                    side=i,
                    previous=f"U+{p.cp:X}",
                    source=f"U+{a[0]:X}",
                    second=f"U+{b[0]:X}",
                    unchanged=f"U+{old[1-i].cp:X}",
                    first_indices=",".join(map(str, a[3])),
                    second_indices=",".join(map(str, b[3])),
                    before_signature="%s/%s" % prior,
                    expected="%s/%s" % sig,
                )
                out["source" + str(i + 1) + "_indices"] = out["first_indices"]
                return out, (parts, moves, pair, None)


def compile_one(native, dest, items):
    table(dest / "recipes.tsv", [o for o, _ in items.values()])
    for part, cps in partition(items):
        shapes = {cp: items[cp][1][2] for cp in cps}
        family = "CJKFont1 " + " ".join(native.edition) + " Contact Study"
        font = make_growth(native, *native.edition, "Regular", part, shapes, {}, family, "TTF")
        stamp(font, "0.115")
        path = save_font(font, dest / (font["name"].getDebugName(6) + ".ttf"))
        check_trial(path, shapes)
    failed = check(dest, all_rows=True)
    for path in dest.glob("*.ttf"):
        face = ft.Face(str(path))
        face.set_var_design_coords([400])
        face.set_pixel_sizes(0, 256)
        for cp, gid in face.get_chars():
            if not gid:
                continue
            r = items[cp][0]
            face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
            view = paint(face.glyph.outline._FT_Outline, groups(r)[r["side"]], 256, (0, 31))
            observed, _ = signature(view)
            if "%s/%s" % observed != r["expected"]:
                failed[cp] = ["internal"]
    return failed


def separate_again(folder, items, failed):
    # Re-use the compiled weight samples. One bit represents five design units.
    from clearance import WEIGHTS, GRID, silhouette, separate
    from assembly import shift_mask

    fixed = set()
    for file in folder.glob("*.ttf"):
        face = ft.Face(str(file))
        axis = face.get_variation_info().axes[0]
        names = sorted(
            {int(axis.minimum), int(axis.maximum), *WEIGHTS[folder.name.split("-")[0]].values()}
        )
        weights = set(names) | {(a + b) / 2 for a, b in zip(names, names[1:])}
        for cp, gid in face.get_chars():
            if not gid or cp not in failed or failed[cp] == ["internal"]:
                continue
            r, (parts, moves, masters, _) = items[cp]
            side = 1 - r["side"]
            vertical = r["structure"][0] == "⿱"
            direction = 1 if side else -1
            step = direction * (GRID if vertical else 1)
            possible = set(range(1, 6))
            for w in sorted(weights):
                face.set_var_design_coords([w])
                face.set_pixel_sizes(0, 200)
                face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
                ims = [silhouette(face.glyph.outline._FT_Outline, ix) for ix in groups(r)]
                possible = {
                    k
                    for k in possible
                    if separate([ims[1 - side], shift_mask(ims[side], step * k)])
                }
                if not possible:
                    break
            if not possible:
                continue
            delta = 5 * min(possible) * direction
            dx, dy = (0, -delta) if vertical else (delta, 0)
            move = (moves[side][0] + dx, moves[side][1] + dy)
            if max(map(abs, move)) > 35:
                continue
            end = groups(r)[0][-1]
            for g in masters:
                boundary = g.endPtsOfContours[end] + 1
                rng = range(boundary, len(g.coordinates)) if side else range(boundary)
                for j in rng:
                    x, y = g.coordinates[j]
                    g.coordinates[j] = (x + dx, y + dy)
                g.recalcBounds(None)
            if any(g.xMin < 0 or g.xMax > 1000 or g.yMin < -120 or g.yMax > 880 for g in masters):
                continue
            r["adjustment"] = delta
            r["move" + str(side + 1)] = ",".join(map(str, move))
            moves[side] = move
            fixed.add(cp)
    return fixed


def run(ed, bank, choice, fit, extra, output):
    native = Native(*ed.split("-"))
    engine = Builder(native, json.loads((bank / (ed + ".json")).read_text()))
    dest = output / ed
    dest.mkdir(parents=True)
    hidden = {code(t) for t in key(choice / ed / "controls.tsv")}
    ids = {shape(native.hb, cp, v) for cp in hidden for v in LANG.values()} - {0}
    for blind, files in [
        (True, [choice / ed / "before.tsv", extra / ed / "recovered.tsv"]),
        (False, [fit / ed / "recipes.tsv", extra / ed / "recipes.tsv"]),
    ]:
        items = {}
        baseline = {}
        for path in files:
            for t, r in key(path).items():
                cp = code(t)
                if cp in baseline:
                    raise ValueError("Duplicate")
                baseline[cp] = r
                if res := engine.propose(r):
                    out, drawing = res
                    out["adjustment"] = 0
                    out["base"] = "neighbour" if path.parent.parent == extra else "fit"
                    if blind and any(p.cp in hidden or p.gid in ids for p in drawing[0]):
                        raise ValueError("leak")
                    items[cp] = res
        print(ed, blind, len(baseline), len(items), flush=True)
        if not items:
            continue
        with TemporaryDirectory() as tmp:
            work = Path(tmp) / ed if blind else dest
            if blind:
                work.mkdir()
            failed = compile_one(native, work, items)
            fixed = separate_again(work, items, failed)
            for cp in fixed:
                del failed[cp]
            for cp in failed:
                del items[cp]
            if fixed:
                for p in work.glob("*.ttf"):
                    p.unlink()
                (work / "recipes.tsv").unlink()
                rejected = compile_one(native, work, items)
                for cp in rejected:
                    del items[cp]
                failed.update(rejected)
            if failed:
                table(
                    dest / ("hidden-rejected.tsv" if blind else "rejected.tsv"),
                    [dict(target=f"U+{cp:X}", reason=str(w)) for cp, w in failed.items()],
                )
            if not blind and failed:
                for p in work.glob("*.ttf"):
                    p.unlink()
                (work / "recipes.tsv").unlink()
                if items and compile_one(native, work, items):
                    raise ValueError("recompile")
        if not blind or not items:
            continue
        old = {}
        for cp, (_, drawing) in items.items():
            parts = old_parts(native, baseline[cp])
            moves = [tuple(map(int, baseline[cp][k].split(","))) for k in ["move1", "move2"]]
            old[cp] = (parts, moves, combine(native, parts, moves), None)
        d = SimpleNamespace(read=lambda cp: baseline[cp]["structure"])
        scores = [
            evaluate(native, d, case) for case in (old, {cp: r[1] for cp, r in items.items()})
        ]
        results = []
        for cp, (receipt, _) in items.items():
            for prefix, rows in zip(("old_", "new_"), scores):
                receipt.update(
                    {
                        prefix + k: v
                        for k, v in rows[cp].items()
                        if k not in ("target", "structure")
                    }
                )
            results.append(receipt)
        table(dest / "controls.tsv", results)
    native.font.close()


if __name__ == "__main__":
    run(sys.argv[1], *map(Path, sys.argv[2:]))
