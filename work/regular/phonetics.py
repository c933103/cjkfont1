"""Proportional additions for the nine missing phonetic entries in the HK inventory."""
from fontTools.misc.transform import Transform
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.svgLib.path import parse_path


def draw_phonetics(font):
    cmap, glyphs = font.getBestCmap(), font.getGlyphSet()
    drawings, advances = {}, {}

    def transformed(char, donor, matrix, advance=None):
        source = cmap[ord(donor)]
        drawing = RecordingPen()
        glyphs[source].draw(TransformPen(drawing, Transform(*matrix)))
        drawings[ord(char)] = drawing
        advances[ord(char)] = font["hmtx"][source][0] if advance is None else advance

    # Rotate about the donor's advance centre and the middle of the x-height.
    transformed("ɐ", "a", (-1, 0, 0, -1, 557, 516))
    transformed("ɔ", "c", (-1, 0, 0, -1, 538, 516))
    transformed("ɛ", "ε", (1, 0, 0, 1, 0, 0))
    transformed("ɪ", "I", (.90, 0, 0, 516 / 728, 0, 0), 365)
    # A half turn keeps contour winding intact. The spacing caron supplies
    # the height and advance used by the other Bopomofo tone marks.
    transformed("ˆ", "ˇ", (-1, 0, 0, -1, 600, 1310))

    # Reuse the n shoulder and left stem. Splice the lower hook of the
    # undotted section of the donor j directly into the right stem.
    n = RecordingPen()
    j = RecordingPen()
    glyphs[cmap[ord("n")]].draw(n)
    glyphs[cmap[ord("j")]].draw(TransformPen(j, Transform(1, 0, 0, 1, 342, 0)))
    eng = RecordingPen()
    eng.moveTo((548, 229))
    for op, args in n.value[5:26]:
        getattr(eng, op)(*args)
    eng.lineTo((467, 96))
    tail = j.value
    inner = next(i for i, (op, pts) in enumerate(tail)
                 if op == "lineTo" and pts == ((467, 96),))
    for op, args in tail[inner + 1:-1]:
        getattr(eng, op)(*args)
    # The original j starts its contour at the bottom. Finish the outer hook.
    stem = next(i for i, (op, pts) in enumerate(tail)
                if op == "moveTo" and pts == ((350, -271),))
    for op, args in tail[stem + 1:stem + 3]:
        getattr(eng, op)(*args)
    eng.closePath()
    drawings[ord("ŋ")] = eng
    advances[ord("ŋ")] = 595

    # o supplies the outer bowl and its stress. Draw the divided counters
    # with integral edges so a rasterizer never sees overlapping contours.
    outer = RecordingPen()
    glyphs[cmap[ord("o")]].draw(outer)
    barred = RecordingPen()
    for op, args in outer.value:
        getattr(barred, op)(*args)
        if op == "closePath":
            break
    paths = {
        "ɵ": (barred, 596,
              "M137 240 C142 105 204 16 306 16 C403 16 455 106 457 240 Z "
              "M457 276 C451 407 391 499 288 499 C193 499 140 404 137 276 Z"),
        # Esh pairs the hooked terminals of j on an upright, full-height stem.
        "ʃ": (RecordingPen(), 408,
              "M56 -260 C13 -260 -13 -242 -18 -219 C-13 -192 8 -180 32 -180 "
              "C54 -180 70 -189 91 -210 L108 -226 C151 -202 158 -144 158 -28 "
              "L158 568 C158 723 210 805 321 805 C369 805 400 786 405 760 "
              "C401 735 382 721 355 721 C332 721 315 733 297 752 L280 768 "
              "C244 742 239 678 239 568 L239 -23 C239 -172 184 -260 56 -260 Z"),
        # Horseshoe U takes the oval's contrast, overshoot and the short
        # head serifs of the clone's lowercase types.
        "ʊ": (RecordingPen(), 596,
              "M64 516 L233 516 L233 488 L190 479 C159 399 136 299 136 205 "
              "C136 79 198 18 297 18 C401 18 458 85 458 205 "
              "C458 303 433 410 403 479 L360 488 L360 516 L529 516 "
              "L529 488 L488 478 C525 387 547 293 547 214 "
              "C547 68 450 -15 296 -15 C144 -15 48 66 48 210 "
              "C48 286 74 386 106 478 L64 488 Z"),
    }
    for char, (drawing, width, path) in paths.items():
        parse_path(path, ReverseContourPen(drawing))
        drawings[ord(char)] = drawing
        advances[ord(char)] = width
    return drawings, advances
