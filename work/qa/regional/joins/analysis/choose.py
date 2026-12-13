"""Keep only locally evidenced improvements. Refuse mismatched source builds."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "neighbours" / "analysis"))
from screened import subset_font, digest, read, write


def role(r):
    i = int(r["side"])
    return (r["structure"][0], i, r["structure"][1 + i], r["before_signature"], r["expected"])


def passes(r, phase):
    return r[phase + "_legacy_pass"] == "True" and r[phase + "_topology"] == "matches"


def adverse(r):
    if passes(r, "old") and not passes(r, "new"):
        return True
    for s in ("192", "384"):
        x, y = [r[m + "_local_share_" + s] for m in ("old", "new")]
        if x and y and round((float(x) - float(y)) * 10000) > 400:
            return True
    return False


def choose(r, m, blocked):
    reasons = []
    if m["reference"] != "local":
        reasons.append("no_local_chart")
    if m["after"] != "pass":
        reasons.append(m["after"])
    if m["reference"] != "none" and float(m["new_distance"]) >= float(m["old_distance"]):
        reasons.append("distance_not_reduced")
    if m["contact_outliers"] != "-":
        reasons.append("contact")
    if float(m["width_excess"]) > 0.15:
        reasons.append("weight")
    if role(r) in blocked:
        reasons.append("control")
    return ",".join(reasons) or "keep"


def plan(study, folder, dest):
    dest.mkdir(parents=True)
    totals = Counter()
    for group in read(folder / "coverage.tsv"):
        ed = group["edition"]
        src = study / ed
        if (
            digest(src / "recipes.tsv") != group["recipes_sha256"]
            or digest(src / "controls.tsv") != group["controls_sha256"]
        ):
            raise ValueError(("Stale inputs", ed))
        blocked = {role(r) for r in read(src / "controls.tsv") if adverse(r)}
        audit = {
            r["target"]: r
            for r in read(folder / ("audit-" + ed.split("-")[1] + ".tsv"))
            if r["edition"] == ed
        }
        chosen = []
        for r in read(src / "recipes.tsv"):
            m = audit.pop(r["target"])
            pick = choose(r, m, blocked)
            if pick != m["result"]:
                raise ValueError("Gate mismatch")
            if pick == "keep":
                chosen.append(r)
        if audit or len(chosen) != int(group["kept"]):
            raise ValueError("Different populations")
        if not chosen:
            continue
        out = dest / ed
        out.mkdir()
        write(out / "recipes.tsv", chosen)
        pending = {int(r["target"][2:], 16) for r in chosen}
        for p in sorted(src.glob("*.ttf")):
            pending.difference_update(subset_font(p, out, pending, family="Contact"))
        if pending:
            raise ValueError("Missing outlines")
        totals[ed] = len(chosen)
    print(sum(totals.values()), totals)


if __name__ == "__main__":
    plan(*map(Path, sys.argv[1:]))
