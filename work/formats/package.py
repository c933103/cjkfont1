"""Package tested font files by deployment, including editable pixel grids."""

import argparse
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from multipart import HERE, ROOT


def package(kind, root, dest, version, revision):
    dest.mkdir(parents=True, exist_ok=True)
    if kind == "static":
        groups = {
            f"Static-{name}": [name] for name in ("OTF", "SubsetOTF", "OTC", "SuperOTC")
        }
    elif kind == "bitmap":
        groups = {"Pixel-8-10-12": ["."]}
    else:
        groups = {
            kind + "-KX-Variable-CFF2": ["Variable/OTF", "Variable/OTC/*/*.otf.ttc"],
            kind + "-KX-Variable-TrueType": [
                "Variable/TTF",
                "Variable/OTC/*/*.ttf.ttc",
                "google-fonts",
            ],
            kind + "-KX-Static-Weights": ["KX-Reviewed-Static", "Mono"],
        }
        if kind != "SansMono":
            groups[kind + "-KX-Android"] = ["android/*/*.ttc", "android/*/*.woff2"]
    for label, patterns in groups.items():
        members = {}
        for pattern in patterns:
            for path in root.glob(pattern) if pattern != "." else [root]:
                files = [path] if path.is_file() else path.rglob("*")
                members.update(
                    {str(p.relative_to(root)): p for p in files if p.is_file()}
                )
        assert members, label
        if kind == "bitmap":
            members.update(
                {f"grids/{p.name}": p for p in (HERE / "grids").glob("*.txt")}
            )
        members.update(
            {"README.md": HERE / "README.md", "OFL.txt": ROOT / "Serif/LICENSE"}
        )
        filename = f"CJKFont1-{version}-r{revision}-{label}.zip"
        with ZipFile(dest / filename, "w") as archive:
            for name, path in sorted(members.items()):
                info = ZipInfo(name)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(
                    info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=6
                )
        with ZipFile(dest / filename) as archive:
            assert archive.testzip() is None
        print(filename, len(members) - 2, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind")
    p.add_argument("root", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("version")
    p.add_argument("revision")
    a = p.parse_args()
    package(a.kind, a.root, a.dest, a.version, a.revision)
