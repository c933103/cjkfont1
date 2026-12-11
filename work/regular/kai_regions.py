"""Select a reviewed Kai study drawing by the CIDs in the cloned Regular Serif."""

from pathlib import Path

from legacy_kai import check_transfer
from kai import brush_outline, draw_kai

REGIONS = ("JP", "KR", "SC", "TC", "HK", "KX")
CONTROLS = "骨青靑"


def regional_drawings():
    groups = {}
    path = Path(__file__).with_name("kai-regional.txt")
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        key, *parts = line.split("|")
        strokes = []
        for part in parts:
            if part in groups:
                strokes.extend(groups[part])
            else:
                kind, *coords = part.split()
                strokes.append((kind, tuple(map(float, coords)), 1))
        groups[key] = strokes
    return {key: brush_outline(strokes) for key, strokes in groups.items() if key.startswith("cid")}


def build_studies(output, source, standalone, kx):
    hk = source("Serif")
    original = draw_kai(hk)
    controls = regional_drawings()
    for index, region in enumerate(REGIONS):
        face = hk if region in ("HK", "KX") else source("Serif", index)
        cmap = face.getBestCmap()
        if region == "KX":
            drawings = {}
            selected = {ord(c): f"cid{kx[c][1]:05}" for c in CONTROLS}
        else:
            drawings = {cp: g for cp, g in original.items() if cmap[cp] == hk.getBestCmap()[cp]}
            for cp, drawing in drawings.items():
                check_transfer("base", region, cp, drawing)
            selected = {ord(c): cmap[ord(c)] for c in CONTROLS}
        for cp, cid in selected.items():
            check_transfer("selected", region, cp, controls[cid])
            drawings[cp] = controls[cid]
        standalone(
            output / f"CJKFont1Kai{region}-Study.otf",
            f"CJKFont1 Kai {region} Study",
            drawings,
            face,
        )
        if face is not hk:
            face.close()
    hk.close()
