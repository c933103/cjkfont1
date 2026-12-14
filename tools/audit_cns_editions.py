"""Separate changes in CNS source positions from changes allowed in a PUA profile."""
import argparse
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from audit_regional_mappings import private, read_source
from future_conflicts import DATA, pinned, read_tsv
from unicode_targets import points


def read_editions(directory, offline):
    sources = json.loads(Path(__file__).with_name("regional_sources.json").read_text())
    march, = [s for s in sources if s["id"] == "CNS15"]
    blobs = {"BMP": "675a90c98884c0ce48bf87c592782360dc5dc5a1",
             "2": "2f3c3b8d2b1764786dc54202982411b847cc2506",
             "3": "b677da2614b69ae6717bf61b1c117b567bc1354c", "15": march["blob"]}
    old, new = {}, {}
    with ZipFile(BytesIO(pinned(directory, "MapingTables.zip"))) as october:
        for plane, blob in blobs.items():
            path = march["path"].replace(" 15.txt", f" {plane}.txt")
            earlier = read_source(dict(march, path=path, blob=blob), directory, offline)
            later = october.read("Unicode/" + Path(path).name).decode("utf-8-sig")
            for text, table in ((earlier, old), (later, new)):
                for line in text.splitlines():
                    position, value = line.split()
                    if position in table:
                        raise ValueError(f"Repeated CNS position {position}")
                    table[position] = int(value, 16)
    return old, new


def private_additions(table):
    """Only private slots may depend on the selected CNS edition."""
    return {cp: pos for pos, cp in table.items() if private(cp)}


def audit(old, new):
    stable, = [r for r in read_tsv("../targets-18.0.0.tsv") if r["group"] == "text"]
    text = {cp for span in stable["inclusive_hex_ranges"].split() for cp in points(span)}
    migrated = {new[k] for k in old.keys() & new.keys() if private(old[k]) and not private(new[k])}
    if len(migrated) != 1604 or not migrated <= text:
        raise ValueError("Review CNS migrations against the stable Unicode coverage target")
    before, after = ({cp: pos for pos, cp in table.items()} for table in (old, new))
    if len(before) != len(old) or len(after) != len(new):
        raise ValueError("Ambiguous reverse mapping within a CNS edition")
    additions = private_additions(old).keys() | private_additions(new).keys()
    if additions & text:
        raise ValueError("A CNS profile would replace a standard mapping")
    rows = ["scalar\tCNS_20260318\tCNS_20261028\tresolved_by"]
    for cp in sorted(before.keys() & after.keys()):
        if before[cp] != after[cp]:
            policy = "private-profile" if cp in additions else "regional-unicode"
            rows.append(f"U+{cp:04X}\t{before[cp]}\t{after[cp]}\t{policy}")
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, help="October MapingTables.zip and March Git blob cache")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--output", type=Path, help="write a candidate TSV instead of comparing")
    args = parser.parse_args()
    result = audit(*read_editions(args.inputs, args.offline))
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    elif result != (DATA / "cns-reassignments.tsv").read_text(encoding="utf-8"):
        raise SystemExit("CNS reassignment snapshot changed")
    print("All 1,604 migrated values are in the Unicode 18 target.")
