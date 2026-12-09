"""Collect all named static regional parts across the upstream weight range."""

import lzma
import shutil
import sys
from contextlib import ExitStack
from pathlib import Path
from fontTools.ttLib import TTCollection
from artwork import WEIGHTS
from release_fonts import PREFIX, compressed


def merge(sources, destination):
    combo = TTCollection()
    with ExitStack() as stack:
        for p in sources:
            coll = stack.enter_context(TTCollection(p, lazy=True, recalcTimestamp=False))
            combo.fonts.extend(coll.fonts)
        names = [f["name"].getDebugName(6) for f in combo.fonts]
        assert len(set(names)) == len(names)
        combo.save(destination)
    with TTCollection(destination, lazy=True) as built:
        assert names == [f["name"].getDebugName(6) for f in built.fonts]
    compressed(destination)
    destination.unlink()


def main(style, source, out):
    out.mkdir(exist_ok=True, parents=True)
    paths = {}
    for s in ([style, "SansMono"] if style == "Sans" else [style]):
        for w in WEIGHTS[s]:
            p = source / f"{PREFIX}-{s}-{w}.ttc"
            with lzma.open(str(p) + ".xz") as inp, p.open("wb") as raw:
                shutil.copyfileobj(inp, raw, 2**20)
            paths[s, w] = p
    if style == "Sans":
        for w in WEIGHTS["SansMono"]:
            merge([paths["Sans", w], paths["SansMono", w]], out / f"{PREFIX}-Sans-and-Mono-{w}.ttc")
    merge(paths.values(), out / f"{PREFIX}-{style}-SuperOTC.ttc")


if __name__ == "__main__":
    main(sys.argv[1], *map(Path, sys.argv[2:]))
