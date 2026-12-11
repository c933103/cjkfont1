"""Collect the ordinary HK Serif parts across all seven weights."""

import json
import lzma
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile

from fontTools.ttLib import TTCollection, TTFont


def build(dist):
    reports = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for bundle in sorted(dist.glob("CJKFont1-*-Serif-HK-*.tar.xz")):
            with tarfile.open(bundle) as tar:
                reports.append(json.load(tar.extractfile("coverage.json")))
                for member in tar:
                    path = Path(member.name)
                    if member.isfile() and path.parent == Path("OTF"):
                        with (work / path.name).open("wb") as dest:
                            shutil.copyfileobj(tar.extractfile(member), dest)
        assert len(reports) == 7
        (dist / "HK-Serif-coverage.json").write_text(json.dumps(reports, indent=2) + "\n")
        collection = TTCollection()
        parts = sorted(work.glob("*.otf"))
        collection.fonts = [TTFont(p, lazy=True, recalcTimestamp=False) for p in parts]
        raw = work / "HK-SuperOTC.ttc"
        try:
            collection.save(raw)
        finally:
            collection.close()
        with TTCollection(raw, lazy=True) as saved:
            assert len(saved.fonts) == len(parts)
            assert all(f["name"].getDebugName(6) == p.stem for f, p in zip(saved.fonts, parts))
        with raw.open("rb") as f, lzma.open(
            dist / "CJKFont1-0.106-Serif-HK-SuperOTC.ttc.xz", "wb", preset=2
        ) as out:
            shutil.copyfileobj(f, out, 2**20)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
