"""Process the verified Unicode build, one family and weight per worker."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

import ots
import uharfbuzz as hb
from preview_inventory import WEIGHTS, BASES, REGIONS as EXPECTED_REGIONS

ROOT = Path(__file__).resolve().parents[1]
MARKS = ROOT / "work/marks-v2"
sys.path.insert(0, str(MARKS))
from name_title_marks import SEQUENCES, REGIONS


def check_faces(path, family, weight, marked):
    regions = REGIONS if marked else BASES
    styles = [family]
    if family == "Sans" and weight in ("Regular", "Bold"):
        styles.append("Sans Mono")
    parts = (1, 2) if "Unicode" in path.name else (3, 4)
    wanted = {(style, region, part) for style in styles for region in regions for part in parts}
    blob = hb.Blob.from_file_path(str(path))
    assert hb.Face(blob).count == len(wanted)
    for i in range(len(wanted)):
        face = hb.Face(blob, i)
        ps = face.get_name(6)
        assert ps.endswith("-" + weight + ("-NTM" if marked else "")), ps
        part = next(n for n in parts if f"Part{n}-" in ps)
        style = "Sans Mono" if "Mono" in ps else family
        region = next(r for r in regions if r + f"Part{part}-" in ps)
        wanted.remove((style, region, part))
        assert ("Name and Title Mark" in face.get_name(1)) == marked
        font = hb.Font(face)
        actual = {pair for pair in SEQUENCES if font.get_variation_glyph(*pair)}
        assert actual == (SEQUENCES if region in REGIONS and part == 1 else set()), ps
        if part == 1 and region == "MO":
            for cp, vs in ((0x237C2, 0xE0100), (0x8534, 0xE0103)):
                assert font.get_nominal_glyph(cp) == font.get_variation_glyph(cp, vs)
                assert font.get_variation_glyph(cp, vs + 1) not in (None, font.get_nominal_glyph(cp))
    assert not wanted
    result = ots.sanitize(str(path), capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr[:1000])


def package(family, weight):
    assert set(REGIONS) == EXPECTED_REGIONS == {"HK", "MO", "TC", "SC"}
    assert weight in WEIGHTS[family]
    with (ROOT / "work/unicode/coverage.tsv").open() as f:
        row, = [r for r in csv.DictReader(f, delimiter="\t")
                if (r["family"], r["weight"]) == (family, weight)]
    assert (row["Han"], row["IVS"], row["SVS"]) == ("102999", "29642", "1063")
    src = Path("inputs") / family
    with (src / "coverage.tsv").open() as f:
        measured, = csv.DictReader(f, delimiter="\t")
    assert row == measured, {k: (v, measured.get(k)) for k,v in row.items() if measured.get(k) != v}
    sums = []
    for kind, key in (("Unicode", "sha256"), ("Han", "han_sha256")):
        filename = f"CJKFont1{kind}{family}-{weight}.ttc"
        sums.append(f"{row[key]}  {family}/{filename}\n")
    (src.parent / "SHA256SUMS").write_text("".join(sums))
    out = Path("built")
    subprocess.run([sys.executable, str(MARKS / "build_collections.py"), "inputs",
                    family, weight, str(out), "--ucd", "standardized18.txt",
                    "--ucd", "standardized-draft.txt"], check=True)
    dist = Path("packages")
    dist.mkdir()
    with (out / "VERIFICATION.tsv").open() as f:
        checks = list(csv.DictReader(f, delimiter="\t"))
    assert len(checks) == 4
    assert (src / (family + "-LICENSE.txt")).is_file()
    assert (src / "NOTICE.txt").is_file() and (src / "UNICODE-LICENSE.txt").is_file()
    for mode in ("conventional", "name-title-mark"):
        marked = mode != "conventional"
        files = sorted((out / mode).glob("*.ttc"))
        assert len(files) == 2
        archive = dist / f"CJKFont1-0.113-{family}-{weight}-{mode}.zip"
        with ZipFile(archive, "w", ZIP_DEFLATED) as z:
            for path in files:
                check_faces(path, family, weight, marked)
                record, = [r for r in checks if r["file"] == mode + "/" + path.name]
                if "Unicode" in path.name:
                    assert int(record["active_faces"]) == len(REGIONS) * (int(row["editions"]) // len(BASES))
                    assert int(record["shape_checks"]) > 0
                z.write(path, path.name)
            for notice in sorted(src.glob("*.txt")):
                if notice.name != "INSTALL.txt":
                    z.write(notice, notice.name)
            note = (src / "INSTALL.txt").read_text().replace("unicode/selector-sources-0112", "main")
            if marked:
                note = note.replace("-Regular.ttc", "-Regular-NameAndTitleMark.ttc")
                note = note.replace("HK Part ", "HK Name and Title Mark Part ")
                note = note.replace("JP, KR, SC, TC, HK, KX and MO", "HK, MO, TC and SC")
            note += "\nMacau: select MO" + (" Name and Title Mark" if marked else "") + " Parts 1–4 from this preview 2 package.\n"
            z.writestr("INSTALL.txt", note)
            z.write(".github/unicode-ntm-preview.txt", "RELEASE.txt")
            z.write(out / "VERIFICATION.tsv", "VERIFICATION.tsv")
            z.writestr("SHA256SUMS", "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files))
        with ZipFile(archive) as z:
            assert z.testzip() is None
        print("PASS", archive.name, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=WEIGHTS)
    parser.add_argument("weight")
    args = parser.parse_args()
    package(args.family, args.weight)
