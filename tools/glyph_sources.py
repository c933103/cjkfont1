"""Read or export individual unencoded drawings. No mapping or release input."""
import argparse
import csv
from hashlib import sha1
from pathlib import Path
import re
from types import SimpleNamespace

from fontTools.pens.pointPen import SegmentToPointPen
from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.ttLib import TTFont
from fontTools.ufoLib.glifLib import readGlyphFromString, writeGlyphToString

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "work/glyphs"


def records(path):
    with path.open(encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f, delimiter="\t")


def read_glif(key, data):
    glyph = SimpleNamespace(width=0, height=0, lib={}, unicodes=[])
    pen = RecordingPointPen()
    readGlyphFromString(data, glyph, pen, formatVersions=[2])
    if glyph.name != key or glyph.unicodes:
        raise ValueError(f"{key}: wrong form ID or embedded encoding")
    if not pen.value:
        raise ValueError(f"{key}: empty drawing")
    return glyph, pen


class Master:
    """Editable GLIFs and pinned outlines share the same namespace within a master."""

    def __init__(self, master, art=ART):
        self.spec, = [r for r in records(art / "masters.tsv") if r["master"] == master]
        self.folder = art / master
        self.font = None
        self.sources = {}
        donors = self.folder / "donors.tsv"
        if donors.exists():
            for row in records(donors):
                self.add(row["form"], row["donor"])
        for path in self.folder.rglob("*.glif"):
            self.add(path.stem, path)

    def add(self, key, source):
        if not re.fullmatch("g[0-9]{8}", key) or key in self.sources:
            raise ValueError(f"Invalid or duplicate form {key}")
        self.sources[key] = source

    def __enter__(self):
        return self

    def __exit__(self, *args):
        if self.font is not None:
            self.font.close()
            self.font = None

    def open_donor(self):
        path = ROOT / self.spec["collection"]
        digest = sha1(b"blob %d\0" % path.stat().st_size)
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != self.spec["git_blob"]:
            raise ValueError(f"{path}: source revision changed")
        self.font = TTFont(path, fontNumber=int(self.spec["face"]), lazy=True)
        if self.font["head"].unitsPerEm != int(self.spec["upem"]):
            raise ValueError(f"{path}: unexpected em size")
        self.outlines = self.font.getGlyphSet()

    def drawing(self, key):
        source = self.sources[key]
        if isinstance(source, Path):
            return read_glif(key, source.read_bytes())
        if self.font is None:
            self.open_donor()
        glyph = SimpleNamespace(width=self.font["hmtx"][source][0],
                                height=self.font["vmtx"][source][0],
                                lib={"public.verticalOrigin": self.font["VORG"][source]})
        pen = RecordingPointPen()
        self.outlines[source].draw(SegmentToPointPen(pen))
        if not pen.value:
            raise ValueError(f"{key}: empty donor {source}")
        return glyph, pen

    def export(self, key):
        glyph, pen = self.drawing(key)
        return writeGlyphToString(key, glyph, pen.replay, formatVersion=2)

    def check(self):
        # Unmapped drawings are legal. References between drawings must resolve.
        done, visiting = set(), set()

        def visit(key):
            if key in done:
                return
            if key in visiting or key not in self.sources:
                raise ValueError(f"{key}: cyclic or missing component")
            visiting.add(key)
            _, pen = self.drawing(key)
            for op, args, _ in pen.value:
                if op == "addComponent":
                    visit(args[0])
            visiting.remove(key)
            done.add(key)

        for key in self.sources:
            visit(key)
        return len(done)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", help="master from work/glyphs/masters.tsv")
    parser.add_argument("--export", metavar="FORM", help="write one unencoded GLIF to stdout")
    args = parser.parse_args()
    with Master(args.master) as master:
        if args.export:
            print(master.export(args.export), end="")
        else:
            print(f"{args.master}: {master.check():,} source drawings checked")
