"""Check the published HK native BDF designs against independent, size-specific component cells."""

import argparse
import csv
import json
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "work/coverage"))
from pixel import designs


def read_bdf(data, size):
    glyphs = {}
    text = data.decode().splitlines()
    cp = None
    for i, line in enumerate(text):
        if line.startswith("ENCODING "):
            cp = int(line.split()[1])
        elif line.startswith("DWIDTH ") and line != f"DWIDTH {size} 0":
            raise ValueError(line)
        elif line.startswith("BBX ") and line != f"BBX {size} {size} 0 -1":
            raise ValueError(line)
        elif line == "BITMAP":
            if cp is None or cp in glyphs or text[i + size + 1] != "ENDCHAR":
                raise ValueError("Invalid BDF record")
            glyphs[cp] = tuple(
                "".join(f"{b:08b}" for b in bytes.fromhex(row))[:size]
                .replace("1", "#")
                .replace("0", ".")
                for row in text[i + 1 : i + 1 + size]
            )
            cp = None
    return glyphs


def check(archive):
    with (ROOT / "work/coverage/pixel-hk.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    result = {}
    with ZipFile(archive) as bundle:
        for size, parts in designs().items():
            actual = {}
            for n in bundle.namelist():
                if n.startswith(f"{size}px/HK/") and n.endswith(".bdf"):
                    group = read_bdf(bundle.read(n), size)
                    if group.keys() & actual.keys():
                        raise ValueError("Duplicate BDF character")
                    actual.update(group)
            standalone = {ord(k[-1]): v for k, v in parts.items() if k.startswith("F ")}
            for block in (
                (ROOT / f"work/formats/grids/HK-{size}.txt").read_text().strip().split("\n\n")
            ):
                ch, *grid = block.splitlines()
                standalone[ord(ch)] = tuple(grid)
            expected = set(standalone)
            for r in rows:
                cp = int(r["target"], 16)
                expected.add(cp)
                cells = actual[cp]
                split = size // 2 - 1
                if (
                    tuple(row[:split] for row in cells) != parts["L " + r["left"]]
                    or any(row[split] != "." for row in cells)
                    or tuple(row[split + 1 :] for row in cells) != parts["R " + r["right"]]
                ):
                    raise ValueError(f"Component ink or placement differs at {size}px U+{cp:04X}")
            if set(actual) != expected or any(
                actual[cp] != shape for cp, shape in standalone.items()
            ):
                raise ValueError(f"{size}px whole-glyph mismatch")
            if len(set(actual.values())) != len(actual):
                raise ValueError(f"{size}px indistinguishable grid")
            result[size] = {
                "composed": len(rows),
                "standalone": len(standalone),
                "total": len(actual),
            }
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    s = json.dumps(check(a.archive), indent=2)
    a.out.write_text(s + "\n")
    print(s)
