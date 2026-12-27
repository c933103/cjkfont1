"""Enumerate planned fonts separately from the artifacts checked for publication."""
from pathlib import Path
import argparse
import json
from check_name_title_mark_release import validate

BASES = ("JP", "KR", "SC", "TC", "HK", "KX", "MO")
WEIGHTS = {"Sans": ("Thin", "Light", "DemiLight", "Regular", "Medium", "Bold", "Black"),
           "Serif": ("ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "Black")}


def plan(compact):
    for style, weights in ({"Compact Sans": ("Regular",)} if compact else WEIGHTS).items():
        for weight in weights:
            styles = [style]
            if style == "Sans" and weight in ("Regular", "Bold"):
                styles.append("Sans Mono")
            for family in styles:
                for region in BASES:
                    yield dict(style=family, region=region, weight_or_axis=weight,
                               design_or_strike="outline", historical_or_language_variant=region,
                               compatibility_profile="main", format="OTF" if compact else "TTC",
                               subset_or_repertoire="Compact 0.111" if compact else "Unicode 0.113",
                               layout_capable=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["compact", "unicode"])
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.directory
    root.mkdir(parents=True, exist_ok=True)
    compact = args.kind == "compact"
    target = root / "PLAN.json"
    expected = {"instances": list(plan(compact))}
    if not args.check:
        target.write_text(json.dumps(expected, indent=2) + "\n")
        return
    if json.loads(target.read_text()) != expected:
        raise ValueError("the plan changed during the build")
    rows = []
    seen = set()
    for instance in expected["instances"]:
        region = instance["region"]
        outputs = {}
        for marked in (False, True):
            if compact:
                names = [f"CJKFont1CompactSans{region}-Regular{'-NTM' if marked else ''}.otf"]
            else:
                family = instance["style"].split()[0]
                wt = instance["weight_or_axis"]
                mode = "name-title-mark" if marked else "conventional"
                if marked and region not in ("HK", "TC", "SC"):
                    continue
                names = [f"CJKFont1-0.113-{family}-{wt}-{mode}.zip"]
            if all((root / name).is_file() for name in names):
                seen.update(names)
                outputs["marked-default" if marked else "conventional"] = dict(files=names, verified=True)
        rows.append(dict(instance, outputs=outputs))
    if seen != {f.name for f in root.glob("*.otf" if compact else "*.zip")}:
        raise ValueError("unexpected outputs")
    data = {"instances": rows}
    errors = validate(data, root, expected)
    if errors:
        raise ValueError(errors)
    (root / "INVENTORY.json").write_text(json.dumps(data, indent=2) + "\n")
    print("Verified", len(rows), "instances in", len(seen), "files")


if __name__ == "__main__":
    main()
