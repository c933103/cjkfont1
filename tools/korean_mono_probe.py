"""Compare Korean monospace fonts with the unmodified KR preview. No fallback or network."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
from statistics import median
from zipfile import ZipFile

import uharfbuzz as hb

from spacing_probe import ARCHIVES, MARKS, faces, join, shape


# See work/reports/future/korean-mono.md for the five external release URLs.
KOREAN = {
    "NanumGothicCoding-2.5.zip":
        "f4c9b1082cb36d793ccf75a331316c880ef9e4bc229408c22f9d2703b7619a3f",
    "neodgm_code.ttf":
        "0d19cda34cba2c68137d4328820b743141279f8533b5624521f7b325e270a265",
    "Galmuri-v2.40.4.zip":
        "c8b3d9861a62ae73c8b1178091401cd79994812437ef386413f6dd54856e60e7",
    "D2Coding-Ver1.4.0-20261003.zip":
        "17e2da5e2879006eb725b87943f7988736ef8b6c9f8b84bc8e3bdbcb8dd46744",
    "D2Coding-Ver1.3.2-20180524.zip":
        "0f1c9192eac7d56329dddc620f9f1666b707e9c8ed38fe1f988d0ae3e30b24e6",
}
COLUMNS = (
    "font weight upem ascii_count ascii_width space modern_count modern_width"
    " han_basic han_compat han_width wide_marks omega zhe hangul_ink_median"
    " hangul_ink_per_1000 library_ko library_hanja sentence_ko sentence_mixed vertical_metrics"
).split()


def references(folder):
    for name, digest in KOREAN.items():
        path = folder / name
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"unexpected SHA-256 for {path}")
        if name == "neodgm_code.ttf":
            yield "NeoDunggeunmo Code 1.601", "Regular", hb.Font(hb.Face(path.read_bytes()))
            continue
        with ZipFile(path) as z:
            if name.startswith("Galmuri-"):
                for size in (7, 9, 11):
                    data = z.read(f"GalmuriMono{size}.ttf")
                    yield f"Galmuri Mono {size} 2.40.4", "Regular", hb.Font(hb.Face(data))
                continue
            for weight in ("Regular", "Bold"):
                if name.startswith("D2Coding-"):
                    version = name.split("-")[1].removeprefix("Ver")
                    label = f"D2Coding {version}"
                    suffix = "Bold" if weight == "Bold" else ""
                    member = f"D2Coding/D2Coding{suffix}-" + name.split("-", 1)[1][:-4] + ".ttf"
                else:
                    label = "Nanum Gothic Coding 2.5"
                    suffix = "-Bold" if weight == "Bold" else ""
                    member = f"NanumGothicCoding{suffix}.ttf"
                yield label, weight, hb.Font(hb.Face(z.read(member)))

    for weight in ("Regular", "Bold"):
        name = f"CJKFont1-0.113-Sans-{weight}-conventional.zip"
        for font, key in faces(folder / name, ARCHIVES[name]):
            if key[0] == "Sans Mono" and key[2] == "KR":
                yield "CJKFont1 Sans Mono KR 0.113", weight, font


def metrics(label, weight, font):
    def mapped(lo, hi):
        return [g for cp in range(lo, hi + 1) if (g := font.get_nominal_glyph(cp))]

    def widths(gids):
        return join(sorted({font.get_glyph_h_advance(g) for g in gids})) or "-"

    def width(char):
        gid = font.get_nominal_glyph(ord(char))
        return font.get_glyph_h_advance(gid) if gid else "-"

    def total(text, script="Hang"):
        if any(width(char) == "-" for char in text):
            return "-"
        _, positions = shape(font, text, script, "ko")
        return sum(p.x_advance for p in positions)

    face = font.face
    ascii_glyphs = mapped(0x20, 0x7E)
    modern = mapped(0xAC00, 0xD7A3)
    han, compat = mapped(0x4E00, 0x9FFF), mapped(0xF900, 0xFAFF)
    ink = median(font.get_glyph_extents(g).width for g in modern)
    return (label, weight, face.upem, len(ascii_glyphs), widths(ascii_glyphs), width(" "),
            len(modern), widths(modern), len(han), len(compat), widths(han + compat),
            join(width(c) for c in MARKS), width("Ω"), width("Ж"), f"{ink:g}",
            f"{1000 * ink / face.upem:.2f}", total("대학 도서관"), total("大學 圖書館", "Hani"),
            total("대한민국은 민주공화국이다."), total("大韓民國은 民主共和國이다."),
            int(bool(face.reference_table("vmtx").data)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = sorted(metrics(*entry) for entry in references(args.archives))
    with args.output.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)
