"""Paragraph-level Marks v2 prototype. All source offsets are Python code points."""
from dataclasses import dataclass
from itertools import groupby
from math import inf, isfinite
from typing import NamedTuple

import regex
import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen

from name_title_marks import BASES, PAIRS, REGIONS, UNDERSCORE, VS1, VS2

# Distances in paragraph em, independent of the current run's size.
STROKE = .032
AMPLITUDE = .032
CLEARANCE = .06
VERTICAL_OFFSET = .38
GRAPHEME = regex.compile(r"\X")
BREAKS = {"\n", "\r", "\r\n", "\u2028", "\u2029", "\x85"}
TITLES = {cp: (kind, side) for kind, pair in zip(("primary", "secondary"), PAIRS)
          for cp, side in zip(pair, ("open", "close"))}


class Run(NamedTuple):
    text: str
    font: hb.Font
    size: float = 1.0    # run size / paragraph base size


class Span(NamedTuple):
    kind: str
    start: int          # source range including both delimiters
    end: int


class Glyph(NamedTuple):
    gid: int
    x: float            # relative to cluster origin, em, positive right/down
    y: float


class Cluster(NamedTuple):
    start: int          # source range, excluding hidden delimiters
    end: int
    run: int
    glyphs: tuple[Glyph, ...]
    advance: float
    marks: tuple[Span, ...]
    ink_edge: float = 0.0  # lowest ink (LTR) or leftmost ink (TTB), outward


class Placement(NamedTuple):
    cluster: Cluster
    line: int
    pos: float


class Fragment(NamedTuple):
    span: Span
    line: int
    start: float        # inline positions in em, before outer trim
    end: float
    first: bool
    last: bool
    depth: float        # positive below baseline or left of column centre


@dataclass
class Paragraph:
    source: str
    spans: list[Span]
    placements: list[Placement]
    fragments: list[Fragment]
    lines: int


def delimiter(text, marked):
    """Return kind and role only for an exact active sequence."""
    base = ord(text[0])
    if base not in BASES or len(text) > 2:
        return None
    vs = ord(text[1]) if len(text) == 2 else None
    if base == UNDERSCORE:
        role = {VS1: "open", VS2: "close"}.get(vs)
        if marked and vs is None:
            role = "toggle"
        return ("name", role) if role else None
    if vs == VS1 or (vs is None and marked):
        return TITLES[base]
    return None


def resolve(tokens, marked):
    """Pair before shaping. A stack has at most one pending entry per kind."""
    controls = [delimiter(token.group(), marked) for token in tokens]
    # A bare underscore may complete a mixed pair, but it must not steal
    # the closer from an explicit name. Reserve explicit pairs first.
    if marked:
        opener = None
        for i, control in enumerate(controls):
            if control == ("name", "open"):
                opener = i
            elif control == ("name", "close") and opener is not None:
                for j in range(opener + 1, i):
                    if controls[j] == ("name", "toggle"):
                        controls[j] = None
                opener = None

    stack = []
    edges = {}
    spans = []
    for i, control in enumerate(controls):
        if not control:
            continue
        kind, role = control
        index = next((n for n, (k, _) in enumerate(stack) if k == kind), None)
        if role == "open" or (role == "toggle" and index is None):
            if index is not None:      # a fresh explicit opener takes priority
                del stack[index:]
            stack.append((kind, i))
        elif index is not None:
            _, j = stack[index]
            del stack[index:]          # no crossing decorations
            if i == j + 1:             # empty pairs stay literal
                continue
            span = Span(kind, tokens[j].start(), tokens[i].end())
            edges[j] = edges[i] = span
            spans.append(span)
    return edges, spans


def ink_edge(font, glyphs, size, vertical, cache):
    """Measure drawn outlines once per font and glyph for this layout call."""
    sx, sy = font.scale
    edge = 0.0
    for gid, dx, dy in glyphs:
        key = (font, gid)
        if key not in cache:
            pen = BoundsPen(None)
            font.draw_glyph_with_pen(gid, pen)
            cache[key] = pen.bounds
        bounds = cache[key]
        if bounds:
            left, bottom = bounds[:2]
            edge = max(edge, -dx - size * left / sx if vertical else dy - size * bottom / sy)
    return edge


def shape_group(style, run, items, marks, vertical, cache):
    """Shape a contiguous same-run, same-coverage slice. Retain HB clusters."""
    font, size = style.font, style.size
    buf = hb.Buffer()
    buf.add_str("".join(item.group() for item in items))
    buf.guess_segment_properties()
    buf.direction = "ttb" if vertical else "ltr"
    hb.shape(font, buf)
    sx, sy = font.scale
    # HarfBuzz already shears the outlines. Re-centre around the Han cell.
    centre = VERTICAL_OFFSET * font.synthetic_slant
    origin = items[0].start()
    groups = groupby(zip(buf.glyph_infos, buf.glyph_positions), lambda pair: pair[0].cluster)
    pending = None
    for offset, group in groups:
        if pending:
            yield pending._replace(end=origin + offset)
        x = y = 0
        glyphs = []
        for info, pos in group:
            dx = size * ((x + pos.x_offset) / sx - centre)
            dy = -size * (y + pos.y_offset) / sy
            glyphs.append(Glyph(info.codepoint, dx, dy))
            x += pos.x_advance
            y += pos.y_advance
        edge = ink_edge(font, glyphs, size, vertical, cache) if marks else 0.0
        advance = size * (-y / sy if vertical else x / sx)
        pending = Cluster(origin + offset, items[-1].end(), run, tuple(glyphs),
                          advance, marks, edge)
    if pending:
        yield pending


def clusters(runs, tokens, owners, edges, vertical, enabled):
    active = []
    cache = {}

    def slices():
        for i, token in enumerate(tokens):
            if i in edges:
                span = edges[i]
                if span.start == token.start():
                    active.append(span)
                else:
                    active.pop()
                continue
            # Isolate visible delimiters so the font cannot pair them again.
            # Leave ccmp enabled for all surrounding text, including IVS.
            isolate = enabled and ord(token.group()[0]) in BASES
            yield (owners[token.start()], tuple(active), i if isolate else None), token

    for (run, marks, _), items in groupby(slices(), lambda pair: pair[0]):
        yield from shape_group(runs[run], run, [t for _, t in items], marks, vertical, cache)


def radius(span):
    return STROKE / 2 + (0 if span.kind == "name" else AMPLITUDE)


def decorate(placements, *, vertical=False):
    """Join runs on each line. Move whole fragments to clear ink and nested marks."""
    parts = {}
    depth = {}
    parents = {}
    for c, line, pos in placements:
        parent = None
        for span in c.marks:
            lines = parts.setdefault(span, {})
            start = lines[line][0] if line in lines else pos
            lines[line] = (start, pos + c.advance)
            key = span, line
            nominal = (.284 if span.kind == "primary" else .194)
            if vertical:
                nominal += VERTICAL_OFFSET
            depth[key] = max(depth.get(key, nominal), c.ink_edge + CLEARANCE + radius(span))
            if parent:
                parents[key] = parent
            parent = key

    # Parents enter the dict first. Propagate clearance from the inside out.
    for key in reversed(depth):
        if key in parents:
            outer = parents[key]
            separation = radius(key[0]) + radius(outer[0]) + .016
            depth[outer] = max(depth[outer], depth[key] + separation)

    for span, lines in parts.items():
        for i, (line, (start, end)) in enumerate(lines.items()):
            yield Fragment(span, line, start, end, i == 0, i == len(lines) - 1,
                           depth[span, line])


def layout(runs, *, region, marked=False, vertical=False, width=inf, tracking=0):
    """Lay out mixed-size LTR or TTB runs under one named edition's policy.

    Supply the base font's run for each grapheme. If split, the base owns
    its entire grapheme. Width and tracking use paragraph em. Breaks reset pairing.
    """
    if width <= 0:
        raise ValueError("line width must be positive")
    runs = list(runs)
    if any(not isfinite(r.size) or r.size <= 0 for r in runs):
        raise ValueError("run size must be finite and positive")
    source = "".join(r.text for r in runs)
    owners = [i for i, r in enumerate(runs) for _ in r.text]
    enabled = region in REGIONS
    placements, spans = [], []
    line = 0
    tokens = []

    def flush():
        nonlocal line
        edges, found = resolve(tokens, marked) if enabled else ({}, [])
        spans.extend(found)
        cursor = 0
        for c in clusters(runs, tokens, owners, edges, vertical, enabled):
            pos = cursor + tracking if cursor else 0
            if cursor and pos + c.advance > width + 1e-9:
                line += 1
                pos = 0
            placements.append(Placement(c, line, pos))
            cursor = pos + c.advance
        tokens.clear()

    for token in GRAPHEME.finditer(source):
        if token.group() in BREAKS:
            flush()
            line += 1
        else:
            tokens.append(token)
    flush()
    return Paragraph(source, spans, placements, list(decorate(placements, vertical=vertical)), line + 1)
