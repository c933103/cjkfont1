"""Build and test one upstream static weight or the variable family in all five regions."""

import argparse, csv, hashlib, io, json, lzma, os, shutil, sys, tarfile
from pathlib import Path
from zipfile import ZipFile
import uharfbuzz as hb
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont, TTCollection, newTable
from artwork import HERE, ROOT, REGIONS, WEIGHTS, collection, face_index, variable_path, family
from fonts import VERSION, STAMP, name_base, naming, subfont, save_font
from masters import shape, LANG
from off5 import build as wide_font, native_outlines

sys.path.insert(0, str(HERE.parent / "formats"))
from multipart import partition, collect
from variable import web_collection

PREFIX = "CJKFont1-" + VERSION
LOCALE = {
    "JP": "Japan",
    "KR": "Korea",
    "SC": "SimplifiedChinese",
    "TC": "TraditionalChinese",
    "HK": "HongKong",
}


def compressed(path):
    target = path.with_suffix(path.suffix + ".xz")
    with path.open("rb") as source, lzma.open(target, "wb", preset=2) as dest:
        shutil.copyfileobj(source, dest, 2**20)
    return target


def archive(root, out):
    # A solid archive shares the repeated Noto tables between region files.
    filters = [{"id": lzma.FILTER_LZMA2, "preset": 2, "dict_size": 64 << 20}]
    with lzma.open(out, "wb", filters=filters) as stream, tarfile.open(
        fileobj=stream, mode="w|"
    ) as bundle:
        for p in sorted(root.rglob("*")):
            if p.is_file():
                info = tarfile.TarInfo(p.relative_to(root).as_posix())
                info.size = p.stat().st_size
                info.mode = 0o644
                with p.open("rb") as f:
                    bundle.addfile(info, f)


def pinned(data, weight):
    face = hb.Face(data)
    o = hb.SubsetInput()
    o.keep_everything()
    o.flags |= hb.SubsetFlags.DOWNGRADE_CFF2 | hb.SubsetFlags.GLYPH_NAMES
    assert o.pin_axis_location(face, "wght", weight)
    return o.subset(face).blob.data


def preserve_hk(data, prior, base):
    # The v0.102 Regular face has additional phonetics, signs, and earlier Han.
    # Carry their exact CFF outlines and metrics into the enlarged HK Regular.
    original = hb.Face(base, 4)
    with TTFont(io.BytesIO(prior), recalcTimestamp=False) as old, TTFont(
        io.BytesIO(data), recalcTimestamp=False
    ) as f:
        oldmap = old.getBestCmap()
        cmap = f.getBestCmap().copy()
        order = list(f.getGlyphOrder())
        top = f["CFF "].cff.topDictIndex[0]
        cs = top.CharStrings
        gly = old.getGlyphSet()
        sorg = hb.Font(hb.Face(prior))
        if "VORG" not in f:
            v = newTable("VORG")
            v.majorVersion = 1
            v.minorVersion = 0
            v.defaultVertOriginY = 880
            v.VOriginRecords = {}
            f["VORG"] = v
        # Subset fonts retain the original CIDs, which may be sparse. Allocate a
        # free CID independently of the sequential glyph index.
        used_cids = {int(name[3:]) for name in order if name.startswith("cid")}
        next_cid = 1
        for cp in sorted(set(oldmap) - set(original.unicodes)):
            src = oldmap[cp]
            adv = old["hmtx"][src][0]
            if cp in cmap:
                n = cmap[cp]
                index = f.getGlyphID(n)
            else:
                index = len(order)
                cid = index
                if cid in used_cids:
                    while next_cid in used_cids:
                        next_cid += 1
                    cid = next_cid
                assert cid <= 65535
                used_cids.add(cid)
                n = f"cid{cid:05}"
                order.append(n)
                cmap[cp] = n
                cs.charStrings[n] = index
                top.FDSelect.append(0)
            fd = top.FDSelect[index]
            private = top.FDArray[fd].Private
            pen = T2CharStringPen(
                None if adv == private.defaultWidthX else adv - private.nominalWidthX, None
            )
            gly[src].draw(pen)
            new = pen.getCharString(private=private, globalSubrs=f["CFF "].cff.GlobalSubrs)
            if index == len(cs.charStringsIndex):
                cs.charStringsIndex.append(new)
            else:
                cs.charStringsIndex[index] = new
            f["hmtx"][n] = old["hmtx"][src]
            f["vmtx"][n] = old["vmtx"][src]
            origin = sorg.get_glyph_v_origin(old.getGlyphID(src))[1]
            if origin != f["VORG"].defaultVertOriginY:
                f["VORG"].VOriginRecords[n] = origin
        top.CIDCount = max(top.CIDCount, max(used_cids, default=0) + 1)
        top.charset = order
        f.setGlyphOrder(order)
        f["maxp"].numGlyphs = len(order)
        for t in f["cmap"].tables:
            if t.isUnicode() and t.format in (4, 12):
                t.cmap.update({c: n for c, n in cmap.items() if t.format == 12 or c < 65536})
        buf = io.BytesIO()
        f.save(buf)
        return buf.getvalue()


def local_codes(style, region):
    base = family(style)
    p = ROOT / base / "SubsetOTF" / region / f"Noto{base}{region}-Regular.otf"
    return set(hb.Face(p.read_bytes()).unicodes)


def han():
    out = set()
    for line in (HERE.parent / "coverage/han-18-ranges.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            a, b = line.split("..")
            out.update(range(int(a, 16), int(b, 16) + 1))
    return out


def sha_file(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify_part(path, expected, wght=None):
    f = hb.Font(hb.Face(path.read_bytes()))
    assert set(f.face.unicodes) == expected
    if wght is not None:
        f.set_variations({"wght": wght})
    for cp in expected:
        gid = f.get_nominal_glyph(cp)
        assert gid


def parts(style, r, weight, root, base, ext, original, local, subset_base=None, flavor=None):
    all_base = set(base.unicodes)
    exp = set(ext.unicodes)
    full = all_base | exp
    result = []
    suffix = flavor.lower() if flavor else "otf"
    lowest = min(WEIGHTS[style], key=WEIGHTS[style].get)
    style_name = lowest if flavor else weight
    if not flavor:
        with TTFont(io.BytesIO(original.blob.data), fontNumber=original.index) as original_font:
            selection = original_font["OS/2"].fsSelection
            mac_style = original_font["head"].macStyle
    for is_local in (False, True):
        directory = (
            ("Variable/" + flavor + ("/Subset" if is_local else ""))
            if flavor
            else ("SubsetOTF" if is_local else "OTF")
        )
        fam = name_base(style, r, is_local)
        if is_local and subset_base:
            source = subset_base
            target = set(source.unicodes) | exp
        else:
            source = base
            target = ((local & all_base) | exp) if is_local else full
        for part, group in partition(target):
            # The historical HK compatibility face supplies all existing Part 1/2 shapes.
            # Growth partitions include prior HK coverage in the same stable parts.
            source_face = source if part <= 2 else ext
            assert group <= set(source_face.unicodes), (
                style,
                r,
                weight,
                part,
                len(group - set(source_face.unicodes)),
            )
            f = subfont(source_face, group)
            fam_part = fam + f" Part {part}"
            naming(f, fam_part, style_name)
            if not flavor:
                f["OS/2"].usWeightClass = WEIGHTS[style][weight]
                f["OS/2"].fsSelection = selection
                f["head"].macStyle = mac_style
            name = fam_part.replace(" ", "") + "-" + style_name + "." + suffix
            p = save_font(f, root / directory / r / name)
            f.close()
            verify_part(p, group)
            if not is_local:
                result.append(p)
            if is_local and flavor == "TTF" and style != "SansMono":
                target_path = root / "google-fonts" / r / (fam_part.replace(" ", "") + "[wght].ttf")
                target_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, target_path)
    return result


def publish_files(root, dest, style, label, report):
    name = f"{PREFIX}-{style}-{label}"
    (root / "coverage.json").write_text(json.dumps(report, indent=2) + "\n")
    shutil.copyfile(ROOT / family(style) / "LICENSE", root / "OFL.txt")
    shutil.copyfile(HERE / "README.md", root / "README.md")
    dest.mkdir(exist_ok=True, parents=True)
    archive(root, dest / (name + ".tar.xz"))
    (dest / (name + ".json")).write_text(json.dumps(report, indent=2) + "\n")


def statistics(style, region, weight, base, previous, final):
    h = han()
    added = (final - base) & h
    return {
        "family": style,
        "region": region,
        "weight": weight,
        "upstream_han": len(base & h),
        "previous_han": len(previous & h),
        "released_han": len(final & h),
        "net_new_han": len((final - previous) & h),
        "total_nominal": len(final),
        "added_han": [f"{cp:X}" for cp in sorted(added)],
    }


def static(style, weight, masters, work, dest, prior_path):
    src = collection(style, weight)
    data = src.read_bytes()
    native = native_outlines(src, face_index(style, "JP"))
    root = work / "fonts"
    report = []
    paths = []
    for r in REGIONS:
        index = face_index(style, r)
        orig = hb.Face(data, index)
        base = orig
        raw = pinned((masters / (r + ".otf")).read_bytes(), WEIGHTS[style][weight])
        if (style, r, weight) == ("Serif", "HK", "Regular"):
            previous = prior_path.read_bytes()
            raw = preserve_hk(raw, previous, data)
            base = hb.Face(previous)
        ext = hb.Face(raw)
        full = set(orig.unicodes) | set(ext.unicodes)
        p = root / "OFF5" / (name_base(style, r).replace(" ", "") + "-" + weight + "-OFF5.ttf")
        p.parent.mkdir(parents=True, exist_ok=True)
        wide_font(src, index, style, r, weight, native, raw, p)
        paths.extend(parts(style, r, weight, root, base, ext, orig, local_codes(style, r)))
        report.append(statistics(style, r, weight, set(orig.unicodes), set(base.unicodes), full))
        print("Verified", style, weight, r, len(full), flush=True)
    otc = work / (f"{PREFIX}-{style}-{weight}.ttc")
    collect(paths, otc)
    publish_files(root, dest, style, weight, report)
    shutil.move(compressed(otc), dest / (otc.name + ".xz"))


def variable(style, masters, work, dest):
    root = work / "fonts"
    report = []
    for flavor in ("OTF", "TTF"):
        allparts = []
        for r in REGIONS:
            src = variable_path(style, r, flavor)
            base = hb.Face(src.read_bytes())
            ext = hb.Face((masters / (r + "." + flavor.lower())).read_bytes())
            subpath = src.parent / "Subset" / f"Noto{style}{r}-VF.{flavor.lower()}"
            local = hb.Face(subpath.read_bytes()) if subpath.exists() else None
            paths = parts(
                style, r, "Variable", root, base, ext, base, local_codes(style, r), local, flavor
            )
            allparts.extend(paths)
            full = set(base.unicodes) | set(ext.unicodes)
            # Compare both outlines and all regional substitutions after subsetting.
            for p in paths:
                f = hb.Font(hb.Face(p.read_bytes()))
                shared = set(f.face.unicodes) & set(ext.unicodes)
                if not shared:
                    continue
                source = hb.Font(ext)
                for w in [min(WEIGHTS[style].values()), 400, max(WEIGHTS[style].values())]:
                    f.set_variations({"wght": w})
                    source.set_variations({"wght": w})
                    for cp in shared:
                        for lang in LANG.values():
                            a = shape(source, cp, lang)
                            b = shape(f, cp, lang)
                            assert f.get_glyph_extents(b) == source.get_glyph_extents(a)
            if flavor == "TTF" and style != "SansMono":
                android = []
                for p in paths:
                    face = hb.Face(p.read_bytes())
                    f = subfont(face, face.unicodes, axis=(400, 900, 400))
                    out = work / "android-parts" / r / p.name
                    save_font(f, out)
                    f.close()
                    android.append(out)
                d = root / "android" / r / (style + r + "-400-900.ttf.ttc")
                d.parent.mkdir(exist_ok=True, parents=True)
                web_collection(android, d)
            if flavor == "TTF":
                report.append(
                    statistics(style, r, "Variable", set(base.unicodes), set(base.unicodes), full)
                )
        collect(allparts, root / "Variable" / "OTC" / (style + "-VF." + flavor.lower() + ".ttc"))
    publish_files(root, dest, style, "Variable", report)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for n in ("style", "weight"):
        ap.add_argument(n)
    for n in ("masters", "work", "dist"):
        ap.add_argument(n, type=Path)
    ap.add_argument("--prior", type=Path)
    a = ap.parse_args()
    if a.weight == "Variable":
        variable(a.style, a.masters, a.work, a.dist)
    else:
        static(a.style, a.weight, a.masters, a.work, a.dist, a.prior)
