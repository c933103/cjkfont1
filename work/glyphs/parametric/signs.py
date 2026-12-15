"""Supplement the existing description operators, strokes and phonetic signs."""

from pathlib import Path
import json
from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path
import pathops
from draw import contours, part

PREVIOUS = json.loads(
    (Path(__file__).resolve().parents[2] / "regular/regional.json").read_text(
        encoding="utf-8"
    )
)["paths"]


def description(face, name):
    out = RecordingPen()
    if name in ("right", "lower-right"):
        for stroke in contours(face, "⿷" if name == "right" else "⿺"):
            part(out, stroke, lambda x, y: (1000 - x, y))
        return out
    frame = contours(face, "⿴")
    assert len(frame) == 32
    for stroke in (frame if name == "subtract" else frame[:20]):
        part(out, stroke)
    if name == "subtract":
        (line,) = contours(face, "−")
        xs, ys = zip(*(p for _, pts in line for p in pts))
        x0, y0 = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        part(
            out,
            line,
            lambda x, y: (500 + (x - x0) * 390 / (max(xs) - min(xs)), 380 + y - y0),
        )
    elif name == "reflect":
        (arrow,) = contours(face, "↔")
        part(out, arrow, lambda x, y: (500 + (x - 500) * 0.78, 380 + (y - 380) * 0.82))
    elif name == "rotate":
        parse_path(PREVIOUS["⿿"], out)
    else:
        raise ValueError(name)
    return out


# The extra top stroke of KW joins the short diagonal, leaving the other
# diagonal free. Coordinates are in the same em as the existing phonetics.
LINES = {
    "gw": ["M408 768 Q346 638 203 491 Q588 325 851 27", "M695 672 Q558 299 112 34"],
    "kw": [
        "M122 742 H872",
        "M403 742 Q347 617 200 488 Q583 309 842 24",
        "M704 573 Q574 294 121 22",
    ],
    "oe": ["M298 764 L499 14 L708 764", "M100 489 H899"],
    "ah": ["M334 750 Q316 310 81 59", "M613 747 Q807 411 910 62"],
    "hxg": ["M104 712 H521 C521 262 630 61 848 39 L881 206"],
    "sz": ["M247 821 V469 H754 C704 281 521 84 242 -10"],
}

# Serif uses brushed entries and tapering exits at the scale of adjacent
# Bopomofo. Preserve the existing HK Serif Regular stroke outlines.
BRUSH = {
    "gw": [
        "M322 671 C353 668 410 636 405 610 Q387 563 280 462 C451 372 756 197 767 80 C772 30 722 22 690 72 Q583 232 217 452 L212 475 Q323 614 307 661 Z",
        "M583 593 Q690 546 657 507 Q543 252 191 41 L178 61 Q492 301 579 532 L568 585 Z",
    ],
    "kw": [
        "M153 675 Q188 654 219 654 L739 685 C861 703 882 627 798 629 L241 603 Q163 592 144 657 Z",
        "M349 645 L427 648 Q385 549 277 439 C434 358 750 168 753 80 C761 30 707 25 679 74 Q568 231 210 427 L204 449 Q333 581 349 645 Z",
        "M589 533 Q688 491 655 448 Q556 239 182 38 L169 59 Q481 276 581 472 L569 527 Z",
    ],
    "oe": [
        "M231 693 Q259 718 330 679 Q353 663 342 629 L502 122 L641 625 Q651 662 614 689 C650 729 773 666 719 619 L534 55 Q493 -4 456 60 L286 632 Q279 660 231 675 Z",
        "M151 461 Q180 432 247 438 L735 466 C838 487 874 407 801 408 L249 389 Q185 369 145 442 Z",
    ],
    "ah": [
        "M271 672 C303 694 404 629 380 595 Q352 277 144 69 L123 85 Q288 322 302 587 L269 650 Z",
        "M583 683 Q794 443 860 161 C891 66 828 31 800 112 Q733 448 558 670 Z",
    ],
    "hxg": [PREVIOUS["㇤"]],
    "sz": [PREVIOUS["㇥"]],
}


def ink(name, serif, stem):
    result = pathops.Path()
    for recipe in (BRUSH if serif else LINES)[name]:
        path = pathops.Path()
        parse_path(recipe, path.getPen())
        if serif:
            delta = (stem - 68) * (0.60 if name in ("hxg", "sz") else 0.53)
            if delta:
                edge = pathops.Path()
                edge.addPath(path)
                edge.stroke(
                    abs(delta), pathops.LineCap.BUTT_CAP, pathops.LineJoin.ROUND_JOIN, 3
                )
                edge.convertConicsToQuads(0.25)
                path = pathops.op(
                    path,
                    edge,
                    pathops.PathOp.UNION if delta > 0 else pathops.PathOp.DIFFERENCE,
                )
        else:
            path.stroke(
                stem * 0.94, pathops.LineCap.BUTT_CAP, pathops.LineJoin.BEVEL_JOIN, 2
            )
        path.simplify()
        result = pathops.op(result, path, pathops.PathOp.UNION)
    out = RecordingPen()
    result.draw(out)
    return out


def sign(face, name, serif):
    if name not in LINES:
        return description(face, name)
    (upright,) = contours(face, "㇑")
    xs = [pts[-1][0] for op, pts in upright if op in ("moveTo", "lineTo")]
    stem = xs[-1] - xs[1] if serif else xs[2] - xs[0]
    assert 25 <= stem <= 165
    return ink(name, serif, stem)
