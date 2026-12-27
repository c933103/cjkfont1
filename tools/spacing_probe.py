"""Measure Part 1 shaping in eight unmodified CJKFont1 0.113 preview 2 ZIPs."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import unicodedata
from zipfile import ZipFile

import uharfbuzz as hb

from width_probe import LANG


# SHA-256 from the v0.113-ntm-preview2 GitHub release assets.
ARCHIVES = {
    "CJKFont1-0.113-Sans-Bold-conventional.zip":
        "e1bca637d4135cb86c0c2171e9643190ea1e44cdcadf77ed52ae6cc9fe6e8cfd",
    "CJKFont1-0.113-Sans-Bold-name-title-mark.zip":
        "39b1467d15573724dfb7e7136eec3ef7e06e87bb6d243b162caa0a0bf31fbbc3",
    "CJKFont1-0.113-Sans-Regular-conventional.zip":
        "f78f089b75b1d64370d59b7d400d93d36b1ab7d0992e0478d3dc8dde9904daa1",
    "CJKFont1-0.113-Sans-Regular-name-title-mark.zip":
        "a79ebe89ab87d60914b8a6c7b302f1de3f2dbf345591d06a29b8172449163033",
    "CJKFont1-0.113-Serif-Bold-conventional.zip":
        "b85a20e394b5c4279389487bd2ab350391462749f911f6c3a392557c81fb4b0d",
    "CJKFont1-0.113-Serif-Bold-name-title-mark.zip":
        "c1ebf1e6bd9572d35980a250c842d859e8029cbeadd0984a1636f767716ce435",
    "CJKFont1-0.113-Serif-Regular-conventional.zip":
        "845eb850a46c050ee6ba84812d3ccdf58bef2e58e72d0a34e8c588341e7d1e30",
    "CJKFont1-0.113-Serif-Regular-name-title-mark.zip":
        "9e1092ccf5e262133da6c53f167f22b70406638e011f66110ec657a193c31ded",
}
MARKS = "。，、．"
SYLLABLES = "".join(map(chr, range(0xAC00, 0xD7A4)))
JAMO = unicodedata.normalize("NFD", SYLLABLES)
ID = "style weight region default"
MARK_COLUMNS = ID + " language script direction selector marks first_gid mark_gids advances ink_x ink_y"
DIRECTION_MARKS = ".,。，、．：；！？「」"
DIRECTION_COLUMNS = ID + (
    " language script direction word_space ideographic_space marks gids advances ink_x ink_y"
)
RUN_COLUMNS = ID + (
    " modern_count modern_ltr modern_ttb nfd_equal archaic_ltr"
    " ko_space ko_period ko_comma ko_library ko_hanja_library unspaced_library"
    " ko_hangul ko_mixed ko_hanmun ko_student ko_mixed_student tc_student jp_student jp_no_kern"
    " ko_ascii ko_wide ko_ascii_spaced ko_wide_spaced"
    " kana kana_no_kern kana_palt kana_pwid kana_v kana_vpal"
    " single single_palt single_halt single_chws sequence sequence_palt sequence_chws"
    " sequence_v sequence_vpal sequence_vchw"
)


def join(values):
    return " ".join(map(str, values))


def shape(font, text, script, lang, direction="ltr", feature=None):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.direction, buf.script, buf.language = direction, script, lang
    options = {} if feature is None else {feature.lstrip("-"): not feature.startswith("-")}
    hb.shape(font, buf, options)
    gids = [g.codepoint for g in buf.glyph_infos]
    if not gids or 0 in gids:
        raise ValueError(("missing glyph", text[:24], script, lang, direction, feature))
    return gids, buf.glyph_positions


def advance(p, direction):
    return p.x_advance if direction == "ltr" else -p.y_advance


def midpoint(font, gid, p, vertical):
    # Bounding-box midpoint in a 1000-unit em, x rightward, y downward.
    e = font.get_glyph_extents(gid)
    return (round((500 if vertical else 0) + p.x_offset + e.x_bearing + e.width / 2),
            round((0 if vertical else 880) - p.y_offset - e.y_bearing - e.height / 2))


def directions(font, key):
    lang = LANG[key[2]]
    script, left, right = ("Hang", "한", "글") if key[2] == "KR" else ("Hani", "漢", "字")
    for direction in ("ltr", "ttb"):
        gids, widths, xs, ys = [], [], [], []
        for char in " \u3000" + DIRECTION_MARKS:
            ids, positions = shape(font, left + char + right, script, lang, direction)
            _, gid, _ = ids
            p = positions[1]
            widths.append(advance(p, direction))
            if char in DIRECTION_MARKS:
                x, y = midpoint(font, gid, p, direction == "ttb")
                gids.append(gid)
                xs.append(x)
                ys.append(y)
        yield (*key, lang, script, direction, *widths[:2], DIRECTION_MARKS,
               join(gids), join(widths[2:]), join(xs), join(ys))


def punctuation(font, key):
    region = key[2]
    contexts = [(LANG[region], "Hani")]
    if region == "KR":
        contexts += [("ko", "Hang"), ("ko-Hani", "Hani"), ("lzh", "Hani"),
                     ("lzh-KR", "Hani"), ("zh-TW", "Hani")]
    if region == "SC":
        contexts += [("zh-SG", "Hani"), ("zh-MY", "Hani")]
    for lang, script in contexts:
        left, right = "가나" if script == "Hang" else "漢字"
        for direction in ("ltr", "ttb"):
            vertical = direction == "ttb"
            for selector in ("", "\ufe00", "\ufe01"):
                gids, widths, xs, ys = [], [], [], []
                for mark in MARKS:
                    if selector and not font.get_variation_glyph(ord(mark), ord(selector)):
                        raise ValueError(("unmapped pair", key, mark, ord(selector)))
                    ids, pos = shape(font, left + mark + selector + right, script, lang, direction)
                    first, gid, _ = ids  # selector must be consumed
                    p = pos[1]
                    x, y = midpoint(font, gid, p, vertical)
                    gids.append(gid)
                    widths.append(advance(p, direction))
                    xs.append(x)
                    ys.append(y)
                yield (*key, lang, script, direction, f"{ord(selector):04X}" if selector else "base",
                       MARKS, first, join(gids), join(widths), join(xs), join(ys))


def runs(font, key):
    def total(text, script="Hang", lang="ko", direction="ltr", feature=None):
        _, pos = shape(font, text, script, lang, direction, feature)
        return sum(advance(p, direction) for p in pos)

    def features(text, script, lang, direction, *tags):
        return [total(text, script, lang, direction, tag) for tag in (None, *tags)]

    uniform = []
    equal = True
    for direction in ("ltr", "ttb"):
        def modern(text):
            ids, pos = shape(font, text, "Hang", "ko", direction)
            return ids, [(advance(p, direction), p.x_offset, p.y_offset) for p in pos]

        ids, positions = modern(SYLLABLES)
        if len(ids) != len(SYLLABLES):
            raise ValueError(("syllable count", key, direction, len(ids)))
        uniform.append(join(sorted({p[0] for p in positions})))
        equal &= (ids, positions) == modern(JAMO)

    kana = "あいっカトィ"
    sequence = "漢。」「字"
    lang = LANG[key[2]]
    sentence = "学生は学校へ行く。"
    return (*key, len(ids), *uniform, int(equal), total("ᄫᅡᆨ"),
            total(" "), total("."), total(","), total("대학 도서관"), total("大學 圖書館", "Hani"),
            total("大學圖書館", "Hani", "zh-TW"), total("대한민국은 민주공화국이다."),
            total("大韓民國은 民主共和國이다."), total("號松軒, 全州大姓也。", "Hani"),
            total("학생이 학교에 간다."), total("學生이 學校에 간다."),
            total("學生去學校。", "Hani", "zh-TW"), *features(sentence, "Hani", "ja", "ltr", "-kern"),
            *(total("漢" + mark + "字", "Hani") for mark in (".", "。", ". ", "。 ")),
            *features(kana, "Kana", "ja", "ltr", "-kern", "palt", "pwid"),
            *features(kana, "Kana", "ja", "ttb", "vpal"),
            *features("漢、字", "Hani", lang, "ltr", "palt", "halt", "chws"),
            *features(sequence, "Hani", lang, "ltr", "palt", "chws"),
            *features(sequence, "Hani", lang, "ttb", "vpal", "vchw"))


def faces(path, digest):
    checksum = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            checksum.update(block)
    if checksum.hexdigest() != digest:
        raise ValueError(f"unexpected archive digest for {path}")
    _, _, family, weight, mode = path.stem.split("-", 4)
    marked = mode == "name-title-mark"
    suffix = " Name and Title Mark" if marked else ""
    styles = ("Sans", "Sans Mono") if family == "Sans" else ("Serif",)
    regions = "HK MO SC TC".split() if marked else LANG
    expect = {f"CJKFont1 Unicode {style} {r}{suffix} Part 1": (style, weight, r, mode)
              for style in styles for r in regions}
    with ZipFile(path) as archive:
        ttc, = [n for n in archive.namelist() if n.startswith("CJKFont1Unicode") and n.endswith(".ttc")]
        blob = hb.Blob(archive.read(ttc))
    for idx in range(hb.Face(blob).count):
        face = hb.Face(blob, idx)
        name = face.get_name(1)
        if name.endswith(" Part 1"):
            if face.upem != 1000 or face.get_name(2) != weight:
                raise ValueError((name, face.upem, face.get_name(2)))
            yield hb.Font(face), expect.pop(name)
    if expect:
        raise ValueError(("missing selections", expect))


def audit(folder, output):
    marks, samples, axes = [], [], []
    for name, digest in ARCHIVES.items():
        for font, key in faces(folder / name, digest):
            marks.extend(punctuation(font, key))
            axes.extend(directions(font, key))
            samples.append(runs(font, key))
            del font
    for filename, header, rows in (("punctuation-0113.tsv", MARK_COLUMNS, marks),
                                   ("spacing-runs-0113.tsv", RUN_COLUMNS, samples),
                                   ("direction-0113.tsv", DIRECTION_COLUMNS, axes)):
        with (output / filename).open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, delimiter="\t", lineterminator="\n")
            writer.writerow(header.split())
            writer.writerows(sorted(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    audit(args.archives, args.output)
