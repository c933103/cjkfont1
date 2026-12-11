"""Retain additions with matching finished contours, regional component evidence and weight checks."""

from collections import Counter
from pathlib import Path
import sys
import freetype as ft
import numpy as np
from assess_release import (
    HERE,
    ROOT,
    SongTable,
    accord,
    bitmap,
    counter_signature,
    descriptor,
    divisions,
    contour_cut,
    tsv,
    write_rows,
)
from artwork import Master, at, factor, unpack_box
from screen import trial as make_trial
from check_component_fit import check, source_component, weights_for
from copy import deepcopy
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates


def cut_glyph(glyph, first_count, first):
    g = deepcopy(glyph)
    point = g.endPtsOfContours[first_count - 1] + 1
    span = slice(None, point) if first else slice(point, None)
    g.coordinates = GlyphCoordinates(g.coordinates[span])
    g.flags = g.flags[span]
    g.endPtsOfContours = (
        g.endPtsOfContours[:first_count]
        if first
        else [i - point for i in g.endPtsOfContours[first_count:]]
    )
    g.numberOfContours = len(g.endPtsOfContours)
    g.recalcBounds(None)
    return g


def geometry(m, row, pair):
    comp = [source_component(m, m.select(row, s, "HK")) for s in ("first", "second")]
    tops, lows, deltas = zip(*comp)
    base, high = [np.array(g.coordinates, dtype=float) for g in pair]
    delta = high - base
    n = len(lows[0])
    t0 = factor(m.font, 400)
    regular = [top.measure(a + t0 * d)[0] for top, a, d in comp]
    expected = [np.array(unpack_box(row, s)) for s in ("first", "second")]
    for w in weights_for(m, "Serif"):
        t = factor(m.font, w)
        xy = base + t * delta
        native = [a + t * d for a, d in zip(lows, deltas)]
        issues = check(tops, native, (xy[:n], xy[n:]), regular, expected, row["axis"])
        if issues:
            return False
    return True


def candidates_with_spacing(row):
    yield row
    # Keep the witness's component centres as the first choice. A heavier master
    # may need a modestly wider seam. Every resulting drawing must still pass
    # the same optical and independent image tests.
    for gap in (12, 24, 36, 48, 64):
        trial = dict(row)
        for i, side in enumerate(("first", "second")):
            bounds = list(map(int, row[side + "_box"].split()))
            vertical = row["axis"] == "⿱"
            axis = int(vertical)
            delta = (1 if (i == 0) == vertical else -1) * gap // 2
            for j in (axis, axis + 2):
                bounds[j] += delta
            trial[side + "_box"] = " ".join(map(str, bounds))
        yield trial


def screen(inputs, candidates, out, chart_db=None):
    master = Master("Serif")
    song = SongTable(inputs / "ReferenceGlyphs.pdf")
    ref = ft.Face(str(inputs / "BabelStoneHan.ttf"))
    from evidence import checked, BABEL

    checked(inputs / "BabelStoneHan.ttf", BABEL)
    reference_image = lambda cp: bitmap(ref, cp)
    if chart_db is not None:
        from chart_inputs import ChartReference

        chart = ChartReference(chart_db)
        reference_image = chart.image
    rows = tsv(candidates)
    images = {}
    items = []
    count = Counter()
    for i, row in enumerate(rows):
        row["method"] = "islands"
        cp = int(row["target"], 16)
        pair = None
        for adjusted in candidates_with_spacing(row):
            pair = master.shape(adjusted, "HK")
            if pair:
                row = adjusted
                break
        if not pair:
            count["outline"] += 1
            continue
        if not geometry(master, row, pair):
            count["weight or fit"] += 1
            continue
        g = at(pair, factor(master.font, 400))
        n = len(master.select(row, "first", "HK")[1])
        keys = (cp, 0xF0000 + i * 2, 0xF0001 + i * 2)
        images.update(zip(keys, (g, cut_glyph(g, n, True), cut_glyph(g, n, False))))
        items.append((row, keys))
    make_trial(inputs / "trial.ttf", images)
    face = ft.Face(str(inputs / "trial.ttf"))
    kept = []
    from functools import lru_cache

    @lru_cache(maxsize=16000)
    def local(cp, v):
        img = song.image(cp)
        return list(divisions(img.T if v else img))

    from scipy.ndimage import maximum_filter

    def overlap(a, b):
        a, b = a > 80, b > 80
        return min(
            np.count_nonzero(a & maximum_filter(b, 5)) / a.sum(),
            np.count_nonzero(b & maximum_filter(a, 5)) / b.sum(),
        )

    for row, keys in items:
        cp = keys[0]
        v = row["axis"] == "⿱"
        im, a, b = [bitmap(face, k) for k in keys]
        expected = reference_image(cp)
        if counter_signature(im) != counter_signature(expected):
            count["enclosures"] += 1
            continue
        total = overlap(im, expected)
        if total < 0.94:
            count["whole"] += 1
            continue
        parts = [descriptor(x.T if v else x) for x in (a, b)]
        options = list(divisions(expected.T if v else expected))
        ids_score = max(
            (min(accord(parts[i], item[i + 1]) for i in (0, 1)) for item in options), default=0
        )
        if ids_score < 0.93:
            count["target components"] += 1
            continue
        scores = []
        for i, s in enumerate(("first", "second")):
            cut = int(row[s + "_cut"])
            scores.append(
                max(
                    (
                        accord(parts[i], item[i + 1])
                        for item in local(int(row[s], 16), v)
                        if abs(contour_cut(item[0], v) - cut) <= 85
                    ),
                    default=0,
                )
            )
        if min(scores) < 0.94:
            count["regional components"] += 1
            continue
        row.update(
            whole=f"{total:.5f}",
            sides=f"{ids_score:.5f}",
            first_match=f"{scores[0]:.5f}",
            second_match=f"{scores[1]:.5f}",
        )
        if chart_db is not None:
            row.update(zip(("target_source", "target_chart", "target_page"), chart.entries[cp]))
        kept.append(row)
    write_rows(out, kept)
    print("Accepted", len(kept), "of", len(rows), dict(count), flush=True)


if __name__ == "__main__":
    screen(*map(Path, sys.argv[1:]))
