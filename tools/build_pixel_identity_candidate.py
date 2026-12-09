"""Rebuild native pixel outputs for identity checks, using the production grid and font builders."""

import argparse
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "work/coverage"))
from pixel import grids, make_fonts


def build(out):
    grid_dir = out / "grids"
    grids(
        grid_dir, ROOT / "Serif/OTC/NotoSerifCJK-Regular.ttc", ROOT / "work/coverage/pixel-hk.tsv"
    )
    font_dir = out / "fonts"
    make_fonts(font_dir, grid_dir)
    with ZipFile(out / "pixel-candidate.zip", "w", compression=ZIP_DEFLATED) as z:
        for path in sorted(font_dir.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(font_dir))
        z.write(ROOT / "Serif/LICENSE", "OFL.txt")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    build(p.parse_args().out)
