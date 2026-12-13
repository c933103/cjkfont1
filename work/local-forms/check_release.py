"""Recheck published outlines, independent figures and the controls each component depends on."""

import argparse
from collections import defaultdict, Counter
from pathlib import Path
import io

import freetype as ft
import pymupdf

from export import read
from review import source_region
from chart import source_cells
from evidence import checked
from assess_release import write_rows
from contrast import render, topology
from local_drawing import WORK


def signatures(face, gid):
    return tuple(topology(render(face, gid, size), size) for size in (192, 384))


def references(inputs, rows):
    wanted = defaultdict(lambda: defaultdict(set))
    for row in rows:
        wanted[row["chart"]][int(row["page"])].add((int(row["target"][2:], 16), row["comparison"]))
    pins = {
        name: sha
        for sha, name in (
            v.split() for v in (WORK / "hk-growth/references.sha256").read_text().splitlines()
        )
    }
    result = {}
    for chart, pages in wanted.items():
        name = chart + ".pdf"
        checked(inputs / name, pins[name])
        with pymupdf.open(inputs / name) as doc:
            faces = {}
            for page_no, targets in sorted(pages.items()):
                page = doc[page_no - 1]
                for cp, source, fontname, gid in source_cells(page, embedded=True):
                    if (cp, source) not in targets:
                        continue
                    (xref,) = {r[0] for r in page.get_fonts() if r[3].split("+")[-1] == fontname}
                    if xref not in faces:
                        faces[xref] = ft.Face(io.BytesIO(doc.extract_font(xref)[-1]))
                    result[chart, page_no, cp, source] = signatures(faces[xref], gid)
    return result


def dependencies(folder):
    by_role = defaultdict(set)
    for name in ("control", "challenge"):
        for r in read(folder / (name + ".contrast.tsv")):
            if r["topology"] == "disagrees" or r["regional_test"] == "other preference":
                donors = r["hosts"].split()
                for side in range(2):
                    key = (r["structure"][0], side, r["structure"][1 + side], donors[2 * side])
                    by_role[key].add(r["target"])
    return by_role


def released_faces(folder):
    glyphs = {}
    for path in sorted((folder / "OTF/Regular").glob("*.otf")):
        face = ft.Face(str(path))
        for cp, gid in face.get_chars():
            if gid:
                if cp in glyphs:
                    raise ValueError("Duplicate target across parts")
                glyphs[cp] = face, gid
    return glyphs


def audit(inputs, archive, results, rows):
    refs = references(inputs, rows)
    editions = defaultdict(list)
    for row in rows:
        editions[row["style"] + "-" + row["region"]].append(row)
    findings = []
    for edition, group in editions.items():
        glyphs = released_faces(archive / edition)
        if set(glyphs) != {int(r["target"][2:], 16) for r in group} or len(glyphs) != len(group):
            raise ValueError("Wrong release repertoire: " + edition)
        risks = dependencies(results / edition)
        for r in group:
            cp = int(r["target"][2:], 16)
            ref = refs[r["chart"], int(r["page"]), cp, r["comparison"]]
            if (source_region(r["comparison"]) == r["region"]) != (
                r["status"] == "local-source comparison"
            ):
                raise ValueError("Regional evidence label changed")
            actual = signatures(*glyphs[cp])
            stable = actual[0] == actual[1] and ref[0] == ref[1]
            topology = (
                "size sensitive" if not stable else ("matches" if actual == ref else "disagrees")
            )
            form = r["structure"]
            triggers = []
            for side, position in enumerate(("first", "second")):
                host = r[position + "_host"]
                affected = risks[form[0], side, form[side + 1], host]
                if affected:
                    triggers.append(position + " " + host + " " + " ".join(sorted(affected)))
            findings.append(
                dict(
                    edition=edition,
                    target=r["target"],
                    structure=form,
                    evidence=r["status"],
                    source=r["comparison"],
                    font_counts="/".join(map(str, actual)),
                    reference_counts="/".join(map(str, ref)),
                    topology=topology,
                    shared_donor_controls=" | ".join(triggers),
                )
            )
    write_rows(results / "release-checks.tsv", findings)
    print(Counter((r["topology"], bool(r["shared_donor_controls"])) for r in findings))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("inputs", "archive", "results"):
        p.add_argument(field, type=Path)
    args = p.parse_args()
    audit(
        args.inputs,
        args.archive,
        args.results,
        read(Path(__file__).with_name("ADDITION-SOURCES.tsv")),
    )
