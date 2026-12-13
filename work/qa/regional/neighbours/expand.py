"""Find additional pairs in the destination font by matching the two facing edges."""

from collections import defaultdict
from functools import lru_cache
from heapq import nsmallest
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

import numpy as np
from scipy.spatial import cKDTree
from neighbours import Native, LANG, shape, profile, sources, apply, code, key
from nesting import binary
from guard import guard, consensus
import importlib.util
from local_drawing import WORK, partition, make_growth, save_font
from plan_coverage import repertoire
from export import stamp, check_trial

_spec = importlib.util.spec_from_file_location("nested_build", WORK / "nested-forms" / "build.py")
_builder = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_builder)
record, table = _builder.record, _builder.table
from study import evaluate
from fit import Adaptive, LIMIT
from assembly import combine
from clearance import check
from segments import segment
from local_drawing import corroborated, read_targets, difference, BOX_TOL


def slots(f):
    return [(f[0], i, c) for i, c in enumerate(f[1:])]


def additional(native, d, roles, hidden, gids):
    # A shared glyph can corroborate a rare component but never supply points.
    extra = defaultdict(list)
    for cp in sorted(native.cmap):
        if cp in d.local or cp in hidden:
            continue
        f = d.read(cp)
        if not binary(f) or not roles.intersection(slots(f)):
            continue
        ids = {shape(native.hb, cp, lang) for lang in LANG.values()}
        if len(ids) != 1 or ids & (gids | {0}):
            continue
        for p in segment(native.ft, cp, ids.pop(), f, native.edition):
            extra[slots(f)[p.side]].append(p)
    apply(native, extra)
    return extra


def witnesses(pool, extra, blocked, roles, bank):
    for role in roles:
        if bank.get(role) or not extra.get(role):
            continue
        pairs = []
        for p in pool.get(role, ()):
            if p.cp in blocked:
                continue
            matches = []
            for q in extra[role]:
                if q.gid == p.gid or q.ids == p.ids:
                    continue
                dist = difference(p.box, q.box)
                if dist <= BOX_TOL and p.distance(q) <= 0.10:
                    matches.append((p.distance(q), dist, q.cp, q))
            if matches:
                pairs.append((p, min(matches)[-1]))
        if pairs:
            bank[role] = pairs
    return bank


class Search(Adaptive):
    def __init__(self, native, pool, bank):
        super().__init__(native, bank)
        self.lookup = {(p.cp, p.side): p for ps in pool.values() for p in ps}
        self.features = lru_cache(None)(self._features)
        self.tree = lru_cache(None)(self._tree)

    def _features(self, cp, i):
        p = self.lookup[cp, i]
        return profile(p.ink, p.ids[0], 1 - i)

    def _tree(self, role):
        return cKDTree([q.box + q.neighbour for q, v in self.bank[role]])

    def rank(self, cp, f):
        a, b = slots(f)
        if not self.bank.get(a) or not self.bank.get(b):
            return
        if len(self.bank[a]) > len(self.bank[b]):
            a, b = b, a
        for p, u in self.bank[a]:
            for j in self.tree(b).query_ball_point(p.neighbour + p.box, LIMIT, p=np.inf):
                q, v = self.bank[b][j]
                h = (p, u, q, v) if p.side == 0 else (q, v, p, u)
                if (
                    len({t.cp for t in h}) != 4
                    or len({t.gid for t in h}) != 4
                    or any(t.cp == cp or t.ids == f for t in h)
                ):
                    continue
                cost = 0
                for x, w, y in (h[:3], (h[2], h[3], h[0])):
                    old = self.lookup[x.cp, 1 - x.side]
                    cost += int(
                        np.abs(
                            self.features(old.cp, old.side) - self.features(y.cp, y.side)
                        ).sum()
                    )
                    cost += (
                        (old.ink ^ y.ink).bit_count()
                        + 2 * difference(old.box, y.box)
                        + round(200 * x.distance(w))
                    )
                yield cost, h[0].cp, h[2].cp, h

    def draw_pair(self, cp, f):
        best = None
        for score, _, _, hosts in nsmallest(32, self.rank(cp, f), key=lambda x: x[:3]):
            if best and score >= best[0]:
                break
            parts = hosts[::2]
            answer = self.solve(f[0], *(self.masks(p.gid, p.contours) for p in parts), parts)
            if not answer:
                continue
            shifts, cuts = answer
            # Keep every stroke intact in this study.
            if any(cuts):
                continue
            cost = score + 3 * sum(abs(x) + abs(y) for x, y in shifts)
            if best and cost >= best[0]:
                continue
            pair = combine(self.native, parts, shifts)
            if pair:
                best = cost, (hosts, shifts, pair, None, cuts)
        return best[1] if best else None


def compile_checked(native, folder, d, items):
    rows = []
    for cp, r in items.items():
        method = "regional" if len(d.forms[cp]) > 1 else "direct"
        row = record(cp, d, method, r)
        for i in range(2):
            p, w = r[0][2 * i : 2 * i + 2]
            if p.cp not in d.local or p.ids != d.read(p.cp) or w.ids != d.read(w.cp):
                raise ValueError("Invalid source")
            row[f"witness{i+1}_basis"] = "tagged" if w.cp in d.local else "shared"
            row[f"witness{i+1}_match"] = round(1 - p.distance(w), 4)
        rows.append(row)
    if not rows:
        return {}
    table(folder / "recipes.tsv", rows)
    for part, cps in partition(items):
        shapes = {cp: items[cp][2] for cp in cps}
        family = "CJKFont1 " + " ".join(native.edition) + " Neighbour Study"
        font = make_growth(native, *native.edition, "Regular", part, shapes, {}, family, "TTF")
        stamp(font, "0.114")
        path = save_font(font, folder / (font["name"].getDebugName(6) + ".ttf"))
        check_trial(path, shapes)
    return check(folder, all_rows=True)


def run(folder, baseline, inputs, cache, out):
    ed = folder.name
    dest = out / ed
    dest.mkdir(parents=True)
    native = Native(*ed.split("-"))
    pool, d = sources(native, inputs, cache)
    controls = key(folder / "controls.tsv")
    hidden = {code(s) for s in controls}
    gids = {shape(native.hb, cp, v) for cp in hidden for v in LANG.values()} - {0}
    blocked = hidden | {p.cp for ps in pool.values() for p in ps if p.gid in gids}
    rules = consensus(pool, blocked)
    pool = guard(native, pool, rules)
    omitted = (
        set(native.cmap)
        | set(read_targets())
        | {code(s) for s in key(baseline / ed / "recipes.tsv")}
    )
    version = (WORK / "qa/unicode-version.txt").read_text().split(".")[0]
    additions = {
        cp: d.read(cp)
        for cp in repertoire(WORK / f"coverage/han-{version}-ranges.txt")
        if cp not in omitted and binary(d.read(cp))
    }
    missing = {code(t): r["structure"] for t, r in controls.items() if r["built"] == "0"}
    roles = {
        s
        for f in [*missing.values(), *additions.values()]
        for s in slots(f)
        if all(pool.get(k) for k in slots(f))
    }
    # Supplement only roles with no tagged pair. Controls stay hidden in both runs'
    # extra witness set. Tagged donors become available again on new code points.
    first = corroborated(pool, blocked, roles)
    extra = additional(native, d, {k for k in roles if not first.get(k)}, hidden, gids)
    extra = guard(native, extra, rules)
    print(ed, "extra", sum(map(len, extra.values())), flush=True)
    for blind, targets in ((True, missing), (False, additions)):
        bank = witnesses(
            pool,
            extra,
            blocked if blind else set(),
            roles,
            first if blind else corroborated(pool, set(), roles),
        )
        engine = Search(native, pool, bank)
        built = {cp: r for cp, f in targets.items() if (r := engine.draw_pair(cp, f))}
        engine.close()
        engine.features.cache_clear()
        engine.tree.cache_clear()
        print(ed, blind, len(targets), len(built), flush=True)
        if blind:
            if any(p.cp in hidden or p.gid in gids for r in built.values() for p in r[0]):
                raise ValueError("Hidden host")
            with TemporaryDirectory() as tmp:
                scratch = Path(tmp) / ed
                scratch.mkdir()
                failed = compile_checked(native, scratch, d, built)
                for cp in failed:
                    del built[cp]
                receipts = key(scratch / "recipes.tsv") if built else {}
                scores = evaluate(native, d, built)
                if built:
                    table(
                        dest / "recovered.tsv",
                        [dict(receipts[f"U+{cp:X}"], **scores[cp]) for cp in built],
                    )
        else:
            failed = compile_checked(native, dest, d, built)
            if failed:
                table(
                    dest / "rejected.tsv",
                    [
                        dict(target=f"U+{cp:X}", weights=",".join(map(str, w)))
                        for cp, w in failed.items()
                    ],
                )
                for cp in failed:
                    del built[cp]
                for p in dest.glob("*.ttf"):
                    p.unlink()
                (dest / "recipes.tsv").unlink()
                if compile_checked(native, dest, d, built):
                    raise ValueError("Contact after recompilation")
        if not built:
            raise ValueError("Empty study")
    native.font.close()


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
