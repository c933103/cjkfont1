"""Make deterministic, directly installable GitHub Release downloads."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

parser = ArgumentParser(description=__doc__)
for arg in ("compat", "modern", "proof", "report", "out"):
    parser.add_argument(arg, type=Path)
args = parser.parse_args()
here = Path(__file__).resolve().parent
version = (here / "version.txt").read_text().strip()
args.out.mkdir(parents=True, exist_ok=True)
for edition, directory, pattern in (("Compatibility-OTF", args.compat, "*.otf"), ("OFF5", args.modern, "*.ttf")):
    fonts = sorted(p for p in directory.glob(pattern)
                   if edition == "OFF5" or p.name.endswith(("-Regular.otf", "-Study.otf")))
    if len(fonts) != 9:
        raise ValueError(f"Expected nine {edition} fonts")
    files = {p.name: p for p in fonts}
    files.update({"OFL.txt": here.parents[2] / "Serif/LICENSE", "README.md": here / "README.md"})
    dest = args.out / f"CJKFont1-Regular-{version}-{edition}.zip"
    with ZipFile(dest, "w") as archive:
        for name, path in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=6)
for path in (args.proof, args.report):
    (args.out / path.name).write_bytes(path.read_bytes())
files = sorted(p for p in args.out.iterdir() if p.name != "SHA256SUMS")
(args.out / "SHA256SUMS").write_text("".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files))
