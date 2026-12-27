"""Compare the 0.112 provisional selectors and missing IVS with the IVD charts.

The optional review tool requires PyMuPDF and OpenCV. The released font
contains no PDF glyphs. All reference bitmaps stay in the local cache.
"""

import re
from pathlib import Path
from hashlib import sha256
from collections import defaultdict, Counter
from functools import lru_cache
import numpy as np
import cv2

cv2.setNumThreads(1)
cv2.ipp.setUseIPP(False)
import pymupdf as fitz
from repertoire import MAP, ROOT, rows, ivd, source_fonts, uvs
from registry import INPUTS, registry, table

AJ = "Adobe-Japan1"
MJ = "Moji_Joho"
HD = "Hanyo-Denshi"
PDF = {
    MJ: "d7a068800ac72eb48f768287267d85ad6830a4676355edfaeb143ec01816ad6c",
    HD: "b2bcc48560b67cf7ea861cf6273208fbf7331c32a91192deb688b673d7b0eb33",
    AJ: "7713e272075b0d7e377fd71017dbe3df8adc9f835498f635f62fd6e21c44e17a",
}


def pair(r):
    return int(r["base"], 16), int(r["selector"], 16)


def pending():
    return {pair(r): r for r in rows(MAP / "ivs-gaps.tsv") if r["action"] != "add"}


def jis():
    return {pair(r): r for r in rows(MAP / "jis-audit.tsv")}


def extract(folder, coll):
    raw = (folder / "ivd").read_bytes()
    assert sha256(raw).hexdigest() == INPUTS["ivd"][1]
    names = {(c, v): ident for c, v, ident in registry(raw.decode())[coll]}
    path = folder / (coll + ".pdf")
    assert sha256(path.read_bytes()).hexdigest() == PDF[coll]
    wanted = {c for c, v in pending().keys() | jis().keys()}
    doc = fitz.open(path)
    images = {
        name: (xref, mask)
        for xref, mask, w, h, bits, space, _, name, *rest in doc[1].get_images()
    }
    seen = {}
    result = {}
    c = None
    for page in doc[1:]:
        refs = iter(re.findall(rb"/(Im\d+) Do", page.read_contents()))
        words = page.get_text("words")
        for i, (x, y, x1, y1, word, *_) in enumerate(words):
            if (x < 105 or 310 < x < 320) and re.fullmatch(r"[0-9A-F]{4,5}", word):
                c = int(word, 16)
            if not re.fullmatch(r"E01[0-9A-E][0-9A-F]", word):
                continue
            p = c, int(word, 16)
            ref = next(refs).decode()
            assert p not in seen and p in names, (
                page.number,
                p,
                word,
                ref,
                words[i - 1 : i + 3],
            )
            assert words[i + 1][4] == coll and words[i + 2][4] == names[p], (
                p,
                names[p],
                words[i : i + 4],
            )
            seen[p] = page.number + 1
            if c not in wanted:
                continue
            xref, mask = images[ref]
            pix = fitz.Pixmap(doc, xref)
            assert pix.width == pix.height == 128 and pix.n in (1, 3)
            data = np.frombuffer(pix.samples, np.uint8).reshape(128, 128, pix.n)
            a = data[:, :, 0] if pix.n == 1 else cv2.cvtColor(data, cv2.COLOR_RGB2GRAY)
            a = 255 - a
            if mask:
                a = cv2.multiply(
                    a,
                    np.frombuffer(fitz.Pixmap(doc, mask).samples, np.uint8).reshape(
                        128, 128
                    ),
                    scale=1 / 255,
                )
            assert a.max() > 128 and a.mean() < 150, (p, a.mean())
            result[p] = a
        assert next(refs, None) is None, (page.number, coll)
    assert seen.keys() == names.keys(), (
        len(seen),
        len(names),
        list(names.keys() - seen.keys())[:5],
    )
    print(coll, len(seen), len(result), flush=True)
    np.savez_compressed(
        folder / (coll + ".npz"),
        pairs=list(result),
        pages=[seen[p] for p in result],
        ink=list(result.values()),
    )


def load_charts(folder, coll):
    with np.load(folder / (coll + ".npz")) as data:
        pairs = [tuple(map(int, k)) for k in data["pairs"]]
        return dict(zip(pairs, data["ink"])), dict(zip(pairs, map(int, data["pages"])))


def render(face, gid):
    import freetype as ft
    from ctypes import string_at

    face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_RENDER)
    b = face.glyph.bitmap
    assert b.width and b.rows
    return np.frombuffer(
        string_at(b._FT_Bitmap.buffer, b.rows * b.pitch), np.uint8
    ).reshape(b.rows, b.pitch)[:, : b.width]


def candidates(ids, family):
    from extension import compile_drawings
    from fontTools.fontBuilder import FontBuilder
    from fontTools.ttLib.tables._g_l_y_f import Glyph
    from io import BytesIO
    import freetype as ft

    glyphs = {".notdef": Glyph()}
    glyphs.update(
        {k: Glyph(bytes(b)) for k, b in compile_drawings(ids, family, 400).items()}
    )
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap({65: ids[0]})
    for g in glyphs.values():
        g.expand(None)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({g: (1000, 0) for g in glyphs})
    fb.setupHorizontalHeader(ascent=880, descent=-120)
    fb.setupNameTable({"familyName": "Review", "styleName": "Regular"})
    fb.setupOS2()
    fb.setupPost()
    fb.setupMaxp()
    data = BytesIO()
    fb.save(data)
    data.seek(0)
    face = ft.Face(data)
    face.set_pixel_sizes(0, 128)
    return {k: render(face, i) for i, k in enumerate(ids, 1)}


def donors(family):
    import freetype as ft

    path = ROOT / family / "OTC" / ("Noto" + family + "CJK-Regular.ttc")
    f = source_fonts(path.read_bytes())[0]
    lookup = uvs(f)
    face = ft.Face(str(path))
    face.set_pixel_sizes(0, 128)
    return {
        p: render(face, lookup[p[0], int(r["donor"], 16)]) for p, r in jis().items()
    }


def norm(a):
    x, y, w, h = cv2.boundingRect((a > 60).astype("uint8"))
    a = cv2.resize(a[y : y + h, x : x + w], (96, 96), interpolation=cv2.INTER_AREA)
    a = cv2.copyMakeBorder(a, 6, 6, 6, 6, cv2.BORDER_CONSTANT, value=0)
    return cv2.GaussianBlur(a.astype("float32") / 255, (13, 13), 1.8)


def score(a, b):
    return int(
        round(
            float(cv2.matchTemplate(a, b[3:-3, 3:-3], cv2.TM_CCORR_NORMED).max())
            * 10000
        )
    )


def stats(folder, compare, glyphs):
    charts = {}
    siblings = defaultdict(list)
    pages = {}
    for col in PDF:
        ink, pages[col] = load_charts(folder, col)
        for p, a in ink.items():
            charts[col, p] = norm(a)
            siblings[col, p[0]].append(p)

    def best(a, coll, p, omit=None):
        candidates = [
            (score(a, charts[coll, q]), q) for q in siblings[coll, p[0]] if q != omit
        ]
        return max(candidates, default=(0, (0, 0)))

    def result(images, p):
        out = []
        for col in (MJ, HD):
            if (col, p) not in charts:
                continue
            vals = []
            for a in images:
                direct = score(a, charts[col, p])
                rival, other = best(a, col, p, p)
                vals.append((direct, direct - rival, other[1]))
            out.append((col, pages[col][p], vals))
        assert out
        return out

    for p, r in sorted(jis().items()):
        q = p[0], int(r["donor"], 16)
        target = charts[MJ, p]
        rival, other = best(target, AJ, p, q)
        a = charts[AJ, q]
        yield p, "JIS", r["pair_root"], result([a, *(d[p] for d in compare)], p), (
            pages[AJ][q],
            score(target, a) - rival,
            other[1],
        )
    for p, r in sorted((pending() | jis()).items()):
        direct = r["path"].split(">")[-1] if "path" in r else r["pair_root"]
        opts = {direct}
        if r.get("index_roots", "-") != "-":
            opts.update(t.split("=")[1] for t in r["index_roots"].split(","))
        for k in sorted(opts):
            yield p, "pair" if k == direct else "index", k, result(
                [d[k] for d in glyphs], p
            ), None


# Interpreted directly from the registered images, including cases in
# which shape similarity alone gives the wrong answer.
DECISIONS = {
    (0x440B, 0): ("heart-joined", "heart touches left stem"),
    (0x440B, 1): ("heart-separated", "heart separated from left stem"),
    (0x2628B, 0): ("u2628b-j", "wide shallow cross"),
    (0x2628B, 1): ("narrow-box", "narrow steep cross"),
    (0x269E0, 0): ("u269e0-j", "standard upper tip"),
    (0x269E0, 1): ("short-tip-form", "minor upper tip difference"),
    (0x5207, 2): ("u2f850", "short rising foot"),
    (0x5207, 4): ("extended-foot", "rising foot projects farther right"),
    (0x91A7, 0): ("u91a7", "hooked left interior and enclosed top"),
    (0x91A7, 1): ("no-hook", "straight left interior and enclosed top"),
    (0x91A7, 2): ("koseki-454150", "projecting top"),
    (0x9415, 1): ("u9415-j", "short top bars"),
    (0x9415, 3): ("double-cross", "projecting top bars"),
    (0x4543, 3): ("u4543-ue0103", "split grass top"),
    (0x92CC, 3): ("u92cc-ue0103", "fork at start of long sweep"),
    (0x201C3, 1): ("toki-01007170", "top bar"),
    (0x24BC5, 1): ("u2db61-jv", "lower bar"),
}
SAME = (0x43D9, 0x43E2, 0x2314D, 0x28119)
for code in SAME:
    for n in (0, 1):
        DECISIONS[code, n] = (
            ("shared-" if n else "") + f"u{code:x}-j",
            "identical chart ink, separate slot",
        )
HOOK = (0x6B21, 0x59FF, 0x8AEE, 0x8CC7)


def measurements(data):
    # Each row contains the target score, margin and strongest rival.
    def value(m):
        score, margin, other = m
        return f"{score}/{margin}/{other:X}" if other else f"{score}/-/-"

    return {col: (str(page), *(value(m) for m in vals)) for col, page, vals in data}


def resolve_review(data, ids, out):
    old = jis()
    gaps = pending()
    decisions = []
    candidates = []
    choices = defaultdict(dict)
    for p, kind, k, records, aj in data:
        c, v = p
        panels = measurements(records)
        if kind == "JIS":
            r = old[p]
            page, delta, rival = aj
            vals = records[0][2]
            assert records[0][0] == MJ
            chosen = r["donor"]
            checks = [delta] + [m[1] for _, _, li in records for m in li]
            if c in HOOK:
                status = "corrected-MJ"
                chosen = "E0102"
                assert v == 0xE0103 and rival == 0xE0102
            elif c == 0x92CC:
                status = "corrected-MJ"
                chosen = ids["u92cc-jn"]
            elif c in (0x4543, 0x5207, 0x6E23, 0x8846):
                status = "visual-retain"
            elif (
                min(checks) >= 30
                and r["check"] == "same-root"
                and min(m[0] for m in vals) >= 7600
            ):
                status = "corroborated"
            else:
                status = "provisional"
            decisions.append(
                [
                    r["base"],
                    r["selector"],
                    r["MJ"],
                    r["donor"],
                    page,
                    delta if rival else "-",
                    f"{rival:X}" if rival else "-",
                    *panels[MJ],
                    *panels.get(HD, ["-"] * 4),
                    "hooked-top" if (c, v) == (0x59FF, 0xE0103) else "-",
                    status,
                    chosen,
                ]
            )
        else:
            candidates.append(
                [
                    f"{c:X}",
                    f"{v:X}",
                    kind,
                    k,
                    ids[k],
                    *panels.get(MJ, ["-"] * 3),
                    *panels.get(HD, ["-"] * 3),
                ]
            )
            choices[p][k] = records
    table(
        out / "jis-chart.tsv",
        "base selector MJ donor AJ_page AJ_margin AJ_rival MJ_page AJ_MJ Sans_MJ Serif_MJ HD_page AJ_HD Sans_HD Serif_HD Sans_override status chosen",
        decisions,
    )
    table(
        out / "chart-scores.tsv",
        "base selector candidate root form MJ_page Sans_MJ Serif_MJ HD_page Sans_HD Serif_HD",
        candidates,
    )
    assert len(decisions) == len(old) and choices.keys() == gaps.keys() | old.keys()
    used = defaultdict(set)
    for r in rows(MAP / "ivs-gaps.tsv"):
        if r["action"] == "add":
            for col in [MJ, HD]:
                if pair(r) in ivd()[col]:
                    used[col, pair(r)[0]].add(r["form"])
    reviewed = []

    def mean(recs, i):
        values = [m[i] for _, _, li in recs for m in li]
        return round(sum(values) / len(values))

    for p, r in sorted(gaps.items()):
        c, v = p
        direct = r["path"].split(">")[-1]
        recs = choices[p]
        labels = [col for col in [MJ, HD] if p in ivd()[col]]

        def available(k):
            return all(ids[k] not in used[col, c] for col in labels)

        chosen = direct
        status = "pair"
        if (c, v - 0xE0100) in DECISIONS:
            chosen, status = DECISIONS[c, v - 0xE0100]
        else:
            # Prefer the exact selector. Change to an independently named
            # index only with an appreciable gain and sibling discrimination.
            for k in sorted(recs):
                if k == direct or not available(k):
                    continue
                if (
                    mean(recs[k], 0) > mean(recs[chosen], 0) + 90
                    and mean(recs[k], 1) > max(0, mean(recs[chosen], 1))
                    and all(
                        sum(m[0] for m in a) > sum(m[0] for m in b)
                        for (_, _, a), (_, _, b) in zip(recs[k], recs[chosen])
                    )
                ):
                    chosen = k
                    status = "index"
            if min(m[1] for _, _, a in recs[chosen] for m in a) < 20:
                status += "-provisional"
        assert available(chosen), (r, chosen)
        for col in labels:
            used[col, c].add(ids[chosen])
        reviewed.append(
            [r["base"], r["selector"], r["MJ"], r["HD"], ids[chosen], chosen, status]
        )
    table(out / "review.tsv", "base selector MJ HD form source decision", reviewed)
    print(Counter(r[-2] for r in decisions), Counter(r[-1] for r in reviewed))


def source_ids():
    import lzma, csv
    from extension import SOURCES

    ids = {}
    for name in ("strokes.tsv.xz", "variants.tsv.xz", "review.tsv", "adjustments.tsv"):
        p = SOURCES / name
        with (
            lzma.open(p, "rt", encoding="utf-8")
            if p.suffix == ".xz"
            else p.open(encoding="utf-8")
        ) as f:
            for r in csv.DictReader(f, delimiter="\t"):
                assert r["source"] not in ids
                ids[r["source"]] = r["form"]
    return ids


def check_bank(path):
    from inventory import archive, read_dump, SOURCES

    assert (
        sha256(path.read_bytes()).hexdigest()
        == "ab8b623cebaac18cbb172028349e4621338181d2eb560714f154be4285f33ffb"
    )
    entries = {r["source"]: r["strokes"] for r in rows(SOURCES / "review.tsv")}
    with archive(path, "r:gz") as tar:
        assert (
            tar.extractfile("LICENSE.txt").read()
            == (SOURCES / "GlyphWiki-LICENSE.txt").read_bytes()
        )
        actual = dict(read_dump(tar, "dump_newest_only.txt", entries))
        actual.update(
            read_dump(tar, "dump_all_versions.txt", entries.keys() - actual.keys())
        )
        assert actual == entries


def audit(folder, out):
    ids = source_ids()
    roots = {r["pair_root"] for r in jis().values()}
    for r in pending().values():
        roots.add(r["path"].split(">")[-1])
        if r["index_roots"] != "-":
            roots.update(t.split("=")[1] for t in r["index_roots"].split(","))
    compare = []
    glyphs = []
    for family in ["Sans", "Serif"]:
        compare.append({p: norm(a) for p, a in donors(family).items()})
        data = candidates(sorted(ids[k] for k in roots), family)
        glyphs.append({k: norm(data[ids[k]]) for k in roots})
    resolve_review(stats(folder, compare, glyphs), ids, out)


def compare_export(folder, fonts, out, sheets):
    """Re-measure the shipped fonts rather than the proposed drawings."""
    import freetype as ft
    from compare_preview import read
    from PIL import Image, ImageDraw

    targets = jis() | pending()
    printed = {}
    for family in ["Sans", "Serif"]:
        bits = {}
        parts = read(fonts, family)
        for i, part in enumerate(parts):
            mapping = uvs(part[0])
            bank = "Unicode" if i < 2 else "Han"
            face = ft.Face(
                str(fonts / f"CJKFont1{bank}{family}-Regular.ttc"),
                index=(i % 2) * len(part),
            )
            face.set_pixel_sizes(0, 128)
            for p in mapping.keys() & targets.keys():
                assert p not in bits
                bits[p] = render(face, mapping[p])
        assert bits.keys() == targets.keys()
        printed[family] = bits
        del parts, part, face
    panels = {col: load_charts(folder, col) for col in PDF if sheets or col != AJ}
    other = defaultdict(list)

    @lru_cache(maxsize=64)
    def reference(col, p):
        return norm(panels[col][0][p])

    for col, (bank, _) in panels.items():
        for p, image in bank.items():
            other[col, p[0]].append(p)
    results = []
    for i, (p, r) in enumerate(sorted(targets.items())):
        c, v = p
        record = [f"{c:X}", f"{v:X}"]
        for col in [MJ, HD]:
            if p not in panels[col][0]:
                record.extend(["-"] * 3)
                continue
            record.append(panels[col][1][p])
            for family, ink in printed.items():
                a = norm(ink[p])
                direct = score(a, reference(col, p))
                rival = max(
                    (
                        (score(a, reference(col, q)), q[1])
                        for q in other[col, c]
                        if q != p
                    ),
                    default=(0, 0),
                )
                record.append(
                    f"{direct}/{direct-rival[0]}/{rival[1]:X}"
                    if rival[1]
                    else f"{direct}/-/-"
                )
        results.append(record)
        if not sheets:
            continue
        if i % 10 == 0:
            sheet = Image.new("L", (945, 1470), 255)
            draw = ImageDraw.Draw(sheet)
            draw.text(
                (12, 6),
                "Pair and pages                   Moji_Joho                             Hanyo-Denshi                   AJ original                           Sans output                         Serif output",
                fill=0,
            )
        y = i % 10 * 144 + 24
        q = (c, int(r["donor"], 16)) if "donor" in r else None
        draw.multiline_text(
            (10, y + 25),
            f"U+{c:X} {v:X}\nMJ p{record[2]}   HD p{record[5]}"
            + (f"\nAJ {q[1]:X} p{panels[AJ][1][q]}" if q else ""),
            fill=0,
            spacing=8,
        )
        for j, image in enumerate(
            [
                panels[MJ][0].get(p),
                panels[HD][0].get(p),
                panels[AJ][0].get(q),
                *(a[p] for a in printed.values()),
            ]
        ):
            if image is None:
                continue
            tile = Image.fromarray(255 - image)
            tile.thumbnail((128, 128))
            sheet.paste(
                tile, (218 + j * 158 - tile.width // 2, y + 64 - tile.height // 2)
            )
        if i % 10 == 9 or i + 1 == len(targets):
            sheet.save(out / f"review-{i//10+1:03}.png")
    table(
        out / "regular-chart.tsv",
        "base selector MJ_page Sans_MJ Serif_MJ HD_page Sans_HD Serif_HD",
        results,
    )


if __name__ == "__main__":
    from argparse import ArgumentParser

    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--dump", type=Path)
    cli.add_argument("--fonts", type=Path)
    cli.add_argument("--sheets", action="store_true")
    cli.add_argument("--extract", action="store_true")
    args = cli.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    if args.dump:
        check_bank(args.dump)
    for col in PDF:
        if args.extract or not (args.cache / (col + ".npz")).exists():
            extract(args.cache, col)
    if args.fonts:
        compare_export(args.cache, args.fonts, args.out, args.sheets)
    else:
        audit(args.cache, args.out)
