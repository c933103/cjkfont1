"""Select complete Marks v2 graphemes in matching multipart preview faces."""
from dataclasses import dataclass
from hashlib import sha256
from itertools import groupby
from math import isfinite, radians, tan
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import regex
import uharfbuzz as hb

from layout_marks import BREAKS, GRAPHEME, Run
from name_title_marks import REGIONS, SEQUENCES

SELECTOR = regex.compile(r"\p{Variation_Selector}")
IGNORABLE = regex.compile(r"\p{Default_Ignorable_Code_Point}")


@dataclass(frozen=True)
class Style:
    text: str
    family: str = "Sans"
    weight: str = "Regular"
    size: float = 1.0
    slant: float = 0.0

    def __post_init__(self):
        if not isinstance(self.text, str):
            raise ValueError("text must be a string")
        if not isinstance(self.weight, str):
            raise ValueError("weight must be a string")
        if self.family not in ("Sans", "Serif") or not re.fullmatch("[A-Za-z]+", self.weight):
            raise ValueError("expected a preview family and weight")
        if not isfinite(self.size) or self.size <= 0:
            raise ValueError("size must be a positive ratio")
        if not -90 < self.slant < 90:
            raise ValueError("slant must be between -90 and 90 degrees")


def collections(root, family, weight, marked):
    """Stream release ZIP members to private files, or map the extracted TTCs."""
    variant = "name-title-mark" if marked else "conventional"
    suffix = "-NameAndTitleMark" if marked else ""
    names = [f"CJKFont1{kind}{family}-{weight}{suffix}.ttc" for kind in ("Unicode", "Han")]
    version = "0.113" if any(root.glob("CJKFont1-0.113-*.zip")) else "NTM-preview"
    archive = root / f"CJKFont1-{version}-{family}-{weight}-{variant}.zip"
    if archive.is_file():
        with ZipFile(archive) as z:
            checks = {name: digest for digest, name in
                      (row.split() for row in z.read("SHA256SUMS").decode().splitlines() if row.strip())}
            for name in names:
                # HarfBuzz keeps the mapping alive after unlink on POSIX.
                # On Windows a locked mapping needs an independent buffer.
                with TemporaryDirectory(prefix="marks-v2-") as tmp:
                    path = Path(tmp) / name
                    digest = sha256()
                    with z.open(name) as src, path.open("wb") as out:
                        while chunk := src.read(1024 * 1024):
                            digest.update(chunk)
                            out.write(chunk)
                    if digest.hexdigest() != checks[name]:
                        raise ValueError(f"checksum mismatch for {name}")
                    blob = hb.Blob.from_file_path(str(path))
                    try:
                        path.unlink()
                    except PermissionError:
                        del blob
                        blob = hb.Blob(path.read_bytes())
                yield blob
        return
    for folder in (root, root / variant, root / f"{family}-{weight}" / variant):
        if all((folder / name).is_file() for name in names):
            for name in names:
                yield hb.Blob.from_file_path(str(folder / name))
            return
    raise FileNotFoundError(f"need {archive.name} or its two extracted TTCs in {root}")


def load_parts(root, family, weight, region, marked):
    parts = {}
    suffix = " Name and Title Mark" if marked else ""
    prefix = f"CJKFont1 Unicode {family} {region}{suffix} Part "
    for blob in collections(root, family, weight, marked):
        for i in range(hb.Face(blob).count):
            face = hb.Face(blob, i)
            name = face.get_name(1) or ""
            if not name.startswith(prefix):
                continue
            if weight in ("Regular", "Bold") and face.get_name(2) != weight:
                raise ValueError(f"expected {weight} in {name}")
            number = int(name[len(prefix):])
            if number in parts:
                raise ValueError(f"duplicate {name}")
            parts[number] = face
    if set(parts) != {1, 2, 3, 4}:
        raise ValueError(f"incomplete {prefix}set, found {sorted(parts)}")
    first = hb.Font(parts[1])
    if not all(first.get_variation_glyph(base, vs) for base, vs in SEQUENCES):
        raise ValueError("not a Marks v2 preview face")
    return tuple(parts[i] for i in range(1, 5))


def choose(fonts, cluster, offset):
    """Prefer explicit VS coverage to an earlier part's nominal coverage."""
    if cluster in BREAKS:
        return fonts[0]
    bases = [ord(ch) for ch in cluster if not IGNORABLE.fullmatch(ch)]
    pairs = [(ord(a), ord(b)) for a, b in zip(cluster, cluster[1:]) if SELECTOR.fullmatch(b)]
    for font in fonts:
        if (all(font.get_nominal_glyph(cp) for cp in bases) and
                all(font.get_variation_glyph(cp, vs) for cp, vs in pairs)):
            return font
    codes = " ".join(f"U+{ord(ch):04X}" for ch in cluster)
    raise ValueError(f"no part covers the complete grapheme at code point offset {offset} ({codes})")


class Preview:
    """Share collection data across sizes and slants within a single edition."""

    def __init__(self, root, region, marked=False):
        if region not in REGIONS:
            raise ValueError(f"unsupported edition {region}")
        self.root = Path(root)
        self.region = region
        self.marked = marked
        self.faces = {}
        self.fonts = {}

    def fonts_for(self, style):
        key = style.family, style.weight
        if key not in self.faces:
            self.faces[key] = load_parts(self.root, *key, self.region, self.marked)
        styled = (*key, style.slant)
        if styled not in self.fonts:
            fonts = tuple(hb.Font(face) for face in self.faces[key])
            if style.slant:
                for font in fonts:
                    font.synthetic_slant = tan(radians(style.slant))
            self.fonts[styled] = fonts
        return self.fonts[styled]

    def runs(self, styles):
        """Keep input boundaries except inside a grapheme, which follows its base."""
        styles = list(styles)
        source = "".join(s.text for s in styles)
        owners = [i for i, s in enumerate(styles) for _ in s.text]

        def selected():
            for match in GRAPHEME.finditer(source):
                i = owners[match.start()]
                text = match.group()
                font = choose(self.fonts_for(styles[i]), text, match.start())
                yield (i, font), text

        return [Run("".join(t for _, t in group), font, styles[i].size)
                for (i, font), group in groupby(selected(), key=lambda item: item[0])]
