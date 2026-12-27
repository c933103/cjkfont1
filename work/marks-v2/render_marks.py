"""Render UTF-8 text or styled JSON to a self-contained CJKFont1 Marks v2 SVG."""
import argparse
from dataclasses import asdict
import json
from math import inf, isfinite
from pathlib import Path
import sys
from zipfile import BadZipFile

from font_parts import Preview, Style
from layout_marks import layout
from marks_svg import document
from name_title_marks import REGIONS


def render(preview, styles, *, vertical=False, width=inf, tracking=0, em=48):
    if not isfinite(em) or em <= 0 or not isfinite(tracking) or not width > 0:
        raise ValueError("expected positive em and width, and finite tracking")
    styles = list(styles)
    runs = preview.runs(styles)
    result = layout(runs, region=preview.region, marked=preview.marked,
                    vertical=vertical, width=width, tracking=tracking)
    metadata = dict(region=preview.region, marked=preview.marked, vertical=vertical,
                    width=None if width == inf else width, tracking=tracking, em=em,
                    styles=[asdict(style) for style in styles])
    return document(runs, result, vertical=vertical, em=em, metadata=json.dumps(metadata))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True, help="directory with preview ZIPs or TTCs")
    parser.add_argument("--region", choices=REGIONS, required=True)
    parser.add_argument("--marked", action="store_true", help="use the Name and Title Mark edition")
    parser.add_argument("--vertical", action="store_true")
    parser.add_argument("--width", type=float, default=inf, help="inline limit in base em")
    parser.add_argument("--tracking", type=float, default=0, help="space between clusters in base em")
    parser.add_argument("--em", type=float, default=48, help="base size in px")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--text", help="plain text, or read UTF-8 stdin if no source supplied")
    source.add_argument("--input", type=Path, help="plain UTF-8 text file")
    source.add_argument("--runs", type=Path, help="UTF-8 JSON array of style objects")
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".svg":
            raise ValueError("output needs an .svg extension")
        if args.runs or args.input:
            path = args.runs or args.input
            if args.output.resolve() == path.resolve():
                raise ValueError("use a separate output file")
            text = path.read_bytes().decode("utf-8-sig")
        else:
            text = args.text if args.text is not None else sys.stdin.buffer.read().decode("utf-8-sig")
        if args.runs:
            data = json.loads(text)
            if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
                raise ValueError("expected a JSON array of style objects")
            styles = [Style(**r) for r in data]
        else:
            styles = [Style(text)]
        preview = Preview(args.fonts, args.region, args.marked)
        svg = render(preview, styles, vertical=args.vertical, width=args.width,
                     tracking=args.tracking, em=args.em)
        args.output.write_bytes(svg.encode("utf-8"))
    except (ValueError, TypeError, OSError, BadZipFile, KeyError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
