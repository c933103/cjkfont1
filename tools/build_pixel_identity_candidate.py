"""Rebuild native pixel outputs for identity checks, using the production grid and font builders."""

import argparse
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "work/coverage"))
from pixel import grids, make_fonts


def build(out, release_dir=None):
    grid_dir = out / "grids"
    grids(
        grid_dir, ROOT / "Serif/OTC/NotoSerifCJK-Regular.ttc", ROOT / "work/coverage/pixel-hk.tsv"
    )
    font_dir = out / "fonts"
    make_fonts(font_dir, grid_dir)
    if release_dir is not None:
        from build_release import archive, check, stamp

        version = (ROOT / "work/coverage/pixel-version.txt").read_text().strip()
        for path in sorted(font_dir.rglob("*")):
            if path.suffix in (".ttc", ".ttf", ".otf"):
                stamp(path, version)
        check.collections(font_dir)
        files = {p.relative_to(font_dir).as_posix(): p for p in font_dir.rglob("*") if p.is_file()}
        files.update({"grids/" + p.name: p for p in grid_dir.glob("*.txt")})
        files["OFL.txt"] = ROOT / "Serif/LICENSE"
        files["README.md"] = ROOT / "work/coverage/pixel-release-notes.md"
        release_dir.mkdir(parents=True, exist_ok=True)
        archive(release_dir / f"CJKFont1-{version}-Pixel-8-10-12.zip", files)
        return
    with ZipFile(out / "pixel-candidate.zip", "w", compression=ZIP_DEFLATED) as z:
        for path in sorted(font_dir.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(font_dir))
        z.write(ROOT / "Serif/LICENSE", "OFL.txt")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--release-dir", type=Path, help="Stamp and package the named GitHub release.")
    args = p.parse_args()
    build(args.out, args.release_dir)
