"""Paragraph-level Marks v2 prototype. All source offsets are Python code points."""
from dataclasses import dataclass
from itertools import groupby
from math import inf
from typing import NamedTuple

import regex
import uharfbuzz as hb

from name_title_marks import BASES, PAIRS, REGIONS, UNDERSCORE, VS1, VS2

GRAPHEME = regex.compile(r"\X")
BREAKS = {"\n", "\r", "\r\n", "\u2028", "\u2029", "\x85"}
TITLES = {cp: (kind, side) for kind, pair in zip(("primary", "secondary"), PAIRS)
          for cp, side in zip(pair, ("open", "close"))}


class Run(NamedTuple):
    text: str
    font: hb.Font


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


def shape_group(font, run, items, marks, vertical):
    """Shape a contiguous same-run, same-coverage slice. Retain HB clusters."""
    buf = hb.Buffer()
    buf.add_str("".join(item.group() for item in items))
    buf.guess_segment_properties()
    buf.direction = "ttb" if vertical else "ltr"
    hb.shape(font, buf)
    sx, sy = font.scale
    origin = items[0].start()
    groups = groupby(zip(buf.glyph_infos, buf.glyph_positions), lambda pair: pair[0].cluster)
    pending = None
    for offset, group in groups:
        if pending:
            yield pending._replace(end=origin + offset)
        x = y = 0
        glyphs = []
        for info, pos in group:
            glyphs.append(Glyph(info.codepoint, (x + pos.x_offset) / sx, -(y + pos.y_offset) / sy))
            x += pos.x_advance
            y += pos.y_advance
        pending = Cluster(origin + offset, items[-1].end(), run, tuple(glyphs),
                          -y / sy if vertical else x / sx, marks)
    if pending:
        yield pending


def clusters(runs, tokens, owners, edges, vertical, enabled):
    active = []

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
        yield from shape_group(runs[run].font, run, [t for _, t in items], marks, vertical)


def decorate(placements):
    """Merge across font/style boundaries, but never across lines or span IDs."""
    parts = {}
    for placed in placements:
        c = placed.cluster
        for span in c.marks:
            lines = parts.setdefault(span, {})
            limits = lines.setdefault(placed.line, [placed.pos, placed.pos])
            limits[1] = placed.pos + c.advance
    for span, lines in parts.items():
        for i, (line, (start, end)) in enumerate(lines.items()):
            yield Fragment(span, line, start, end, i == 0, i == len(lines) - 1)


def layout(runs, *, region, marked=False, vertical=False, width=inf, tracking=0):
    """Lay out same-size LTR or TTB runs under one named edition's policy.

    Supply the base font's run for each grapheme. If split, the base owns
    its entire grapheme. Width and tracking are em. Breaks reset pairing.
    """
    if width <= 0:
        raise ValueError("line width must be positive")
    runs = list(runs)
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
    return Paragraph(source, spans, placements, list(decorate(placements)), line + 1)
