"""Editable Hong Kong compositions and pinned Latin and Macao masters."""

import csv
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
LATIN = (0x14B, 0x250, 0x254, 0x25B, 0x26A, 0x275, 0x283, 0x28A, 0x2C6)


def hong_kong(font, family):
    # In heavy masters some strokes of 嗰 join the adjacent component.
    # Take a separate pair of mouth contours from 咖 or 嘯 instead.
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    donor = "咖" if family == "Sans" else "嘯"
    contours = []
    recording = RecordingPen()
    glyphs[cmap[ord(donor)]].draw(recording)
    path = RecordingPen()
    for op, args in recording.value:
        getattr(path, op)(*args)
        if op == "closePath":
            box = BoundsPen(None)
            path.replay(box)
            if box.bounds[2] < 391:
                contours.append(path)
            path = RecordingPen()
    assert len(contours) == 2
    result = {}
    for key, right, scale, rise in [
        ("g00012477", "騎", 0.84, 67),
        ("g00012478", "殊", 0.82, 98),
    ]:
        pen = result[key] = RecordingPen()
        for outline in contours:
            transform = (
                (0.85, 0, 0, scale, -17, rise)
                if family == "Sans"
                else (0.72, 0, 0, scale, -17, rise)
            )
            outline.replay(TransformPen(pen, transform))
        glyphs[cmap[ord(right)]].draw(TransformPen(pen, (0.72, 0, 0, 1, 262, 0)))
    return result


def references(family, weight, mono, hk):
    drawings = hong_kong(hk, family)
    widths = {}
    for style in [family] + (["Mono"] if mono else []):
        with TTFont(HERE / (style + ".ttf")) as font:
            gs = font.getGlyphSet(location={"wght": weight})
            cmap = font.getBestCmap()
            for i, c in enumerate(LATIN, 12468):
                name = f"g{i:08d}" + (".mono" if style == "Mono" else "")
                glyph = gs[cmap[c]]
                sy = 1000 / font["head"].unitsPerEm
                sx = 500 / glyph.width if style == "Mono" else sy
                widths[name] = round(sx * glyph.width)
                source = DecomposingRecordingPen(gs)
                glyph.draw(source)
                pen = drawings[name] = RecordingPen()
                source.replay(TransformPen(pen, (sx, 0, 0, sy, 0, 0)))
    # Keep the official reference outlines as a visibly separate interim
    # master across weights. Do not synthesize missing stylistic evidence.
    with TTFont(HERE / "Hei_MSCS.ttf") as font, (HERE / "mscs.tsv").open() as table:
        gs = font.getGlyphSet()
        scale = 1000 / font["head"].unitsPerEm
        for row in csv.DictReader(table, delimiter="\t"):
            source = DecomposingRecordingPen(gs)
            gs[row["glyph"]].draw(source)
            pen = drawings[row["form"]] = RecordingPen()
            source.replay(TransformPen(pen, (scale, 0, 0, scale, 0, 20)))
    return drawings, widths
