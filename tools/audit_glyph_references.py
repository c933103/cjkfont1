"""Replay the initial candidate search without allocating IDs or writing any art."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from fontTools.ttLib import TTFont

from audit_eacc import index_cmap
from audit_regional_mappings import private, read_source
from future_conflicts import cbeta_profile, mark_mapping, read_tsv
from glyph_sources import Master, ROOT
from plan_glyphs import forms, mapping_index, mappings


def references(cache, offline):
    def source(manifest, field, value):
        items = json.loads(Path(__file__).with_name(manifest).read_text(encoding="utf-8"))
        item, = [r for r in items if Path(r[field]).name == value]
        return read_source(item, cache, offline)

    for rep, edition, cmap, face in (("Adobe-GB1", "6", "UniGB", 2),
                                     ("Adobe-CNS1", "7", "UniCNS", 3),
                                     ("Adobe-Japan1", "7", "UniJIS", 0)):
        table = source("mark_sources.json", "path", cmap + "-UTF32-H")
        by_code, standard = index_cmap(table)
        for cp, cid in by_code.items():
            if private(cp):
                yield (rep, edition), cp, f"CID{cid}", standard[cid], [face]

    tables = [source("regional_sources.json", "id", key) for key in ("CBETA", "CBETA-Sanskrit")]
    positions = cbeta_profile(*tables)
    for table in tables:
        for row in csv.DictReader(table.splitlines(), delimiter="\t"):
            cp = int(row["pua"][2:], 16)
            refs = {int(row["unicode"], 16)} if row["unicode"] else set()
            yield ("CBETA", "7b5c279"), cp, positions[cp].split("/")[1], refs, range(5)

    for row in read_tsv("eacc-2004.tsv"):
        refs = {int(row["current_Unicode"][2:], 16)}
        yield ("EACC", "retired-2004"), int(row["former_PUA"][2:], 16), row["EACC_position"], refs, range(5)
    for row in read_tsv("eacc-conflicts.tsv"):
        yield ("EACC", "MARC-8"), int(row["private_scalar"][2:], 16), row["EACC_position"], set(), []


def original_cmaps(master):
    master.open_donor()  # Checks the exact repository blob before reading any faces.
    maps = []
    for i in range(5):
        with TTFont(ROOT / master.spec["collection"], fontNumber=i, lazy=True) as font:
            for table in ("CFF ", "hmtx", "vmtx", "VORG"):
                if font.reader.tables[table].offset != master.font.reader.tables[table].offset:
                    raise ValueError(f"Face {i} no longer shares {table}")
            maps.append(font.getBestCmap())
    return maps


def check(sans, serif, cache, offline):
    masters = (sans, serif)
    cmaps = [original_cmaps(m) for m in masters]
    index = mapping_index(mappings(), set(sans.sources) & set(serif.sources))
    counts = defaultdict(int)
    for rep, cp, position, refs, faces in references(cache, offline):
        row = index[rep][cp]
        expected = set()
        for ref in refs:
            for i in faces:
                pair = tuple(m[i].get(ref) for m in cmaps)
                if None not in pair:
                    expected.add(pair)
        actual = {tuple(m.sources[key] for m in masters) for key in forms(row["forms"])}
        labels = " ".join(f"U+{ref:04X}" for ref in sorted(refs)) or "-"
        if position != row["position"] or labels != row["standard_references"] or actual != expected:
            raise ValueError(f"Review {rep} {position} U+{cp:04X}")
        counts[rep] += 1
    for key, cp in mark_mapping({}).items():
        row = index["Marks", "v1"][cp]
        if row["position"] != key or not forms(row["vertical"]):
            raise ValueError(f"Review mark {key}")
        counts["Marks", "v1"] += 1
    for rep, count in counts.items():
        if count != len(index[rep]):
            raise ValueError(f"Unexpected additional rows in {rep}")
    return sum(counts.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    with Master("Sans-Regular") as sans, Master("Serif-Regular") as serif:
        print(f"{check(sans, serif, args.cache, args.offline):,} proposed mapping rows checked.")
