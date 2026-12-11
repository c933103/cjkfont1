"""Compare HK Serif to independently drawn Hong Kong Character Set Project references."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import sys

import freetype as ft
import numpy as np
import pymupdf

WORK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WORK / "hk-growth"))
from assess_release import bitmap, counter_signature, distance, tsv, write_rows
from chart import normalized


def compare(dump, ids_path, cache, parts, output):
    templates = tsv(WORK / "coverage/hk-serif.tsv")
    recipe = tsv(WORK / "hk-growth/recipes.tsv")
    targets = {
        int(r["target"], 16): (group, r.get("axis", "⿰") + r["components"])
        for group, rows in [("v0.102", templates), ("v0.107", recipe)]
        for r in rows
    }
    entries = {}
    with dump.open() as f:
        for line in f:
            if not line.startswith(" hkcs_m"):
                continue
            name, relation, strokes = (v.strip() for v in line.split("|"))
            m = re.fullmatch(r"hkcs_m([a-f0-9]+)", name)
            if m and int(m[1], 16) in targets:
                entries[int(m[1], 16)] = (name, relation, strokes)
    with ids_path.open() as f:
        source_ids = {
            int(row[0][2:], 16): row[2:]
            for row in csv.reader(f, delimiter="\t")
            if row and row[0].startswith("U+")
        }
    records = {}
    for cp, (cohort, ids) in sorted(targets.items()):
        name = f"hkcs_m{cp:x}"
        status = "no entry"
        if cp in entries:
            _, relation, strokes = entries[cp]
            refs = [s.split(":")[7] if s.startswith("99:") else "" for s in strokes.split("$")]
            matches = [re.match(r"(?:hkcs_[mu]|u)([a-f0-9]+)(?:[-@]|$)", ref) for ref in refs]
            if "unknown" in strokes:
                status = "placeholder"
            elif any("hkcs_char-" in ref for ref in refs) or "hkcs_u25a1" in strokes:
                status = "editorial notation"
            elif (
                relation == f"u{cp:x}"
                and len(matches) == 2
                and all(matches)
                and "".join(chr(int(m[1], 16)) for m in matches) == ids[1:]
            ):
                status = "two named operands match in order"
            else:
                status = "other composition"
        other = source_ids.get(cp, [])
        records[cp] = dict(
            target=f"U+{cp:X}",
            cohort=cohort,
            ids=ids,
            hkcs_ids=" ".join(other),
            exact_hkcs_ids=ids in other if other else "",
            drawing_record=status,
            drawing_url=f"https://glyphwiki.org/wiki/{name}" if cp in entries else "",
            svg_sha256="",
            font_enclosures="",
            hkcs_enclosures="",
            distance_px="",
            tested_related_characters="",
            closest="",
            margin_px="",
        )
    candidates = [
        cp
        for cp, r in records.items()
        if r["drawing_record"] == "two named operands match in order"
    ]
    cache.mkdir(parents=True, exist_ok=True)

    def retrieve(cp):
        path = cache / f"{cp:x}.svg"
        if not path.is_file():
            data = subprocess.check_output(
                [
                    "curl",
                    "-fLs",
                    "--retry",
                    "2",
                    "--max-time",
                    "25",
                    f"https://glyphwiki.org/glyph/hkcs_m{cp:x}.svg",
                ]
            )
            assert b"<path" in data or b"<polygon" in data
            path.write_bytes(data)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(retrieve, candidates))
    references = {}
    peers = defaultdict(set)
    faces = {}
    for part in parts:
        face = ft.Face(str(part))
        for cp, gid in face.get_chars():
            if gid and cp in records:
                faces[cp] = face
    assert set(faces) == set(records)
    for cp in candidates:
        data = (cache / f"{cp:x}.svg").read_bytes()
        records[cp]["svg_sha256"] = hashlib.sha256(data).hexdigest()
        with pymupdf.open(stream=data, filetype="svg") as doc:
            pm = doc[0].get_pixmap(colorspace=pymupdf.csGRAY, alpha=False)
            img = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.stride)[
                :, : pm.width
            ]
            references[cp] = normalized(255 - img)
        ids = records[cp]["ids"]
        for pos in (1, 2):
            peers[ids[0], pos, ids[pos]].add(cp)
    for cp, ref in references.items():
        r = records[cp]
        ids = r["ids"]
        im = normalized(bitmap(faces[cp], cp))
        correct = distance(im, ref)
        related = (peers[ids[0], 1, ids[1]] | peers[ids[0], 2, ids[2]]) - {cp}
        wrong, foil = min(((distance(im, references[q]), q) for q in related), default=(None, None))
        r.update(
            font_enclosures=counter_signature(im),
            hkcs_enclosures=counter_signature(ref),
            distance_px=round(correct, 3),
            tested_related_characters=len(related),
            closest=f"U+{foil:X}" if foil else "",
            margin_px=round(wrong - correct, 3) if foil else "",
        )
    write_rows(output, list(records.values()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("dump", "ids_path", "cache", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("parts", type=Path, nargs="+")
    compare(**vars(p.parse_args()))
