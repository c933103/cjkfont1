"""Attach finished, checksummed packages to the baseline GitHub Release."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
dest = Path(sys.argv[1])
version = (root / "work/regular/release/version.txt").read_text().strip()
revision = (root / "work/formats/revision.txt").read_text().strip()
tag = "v" + version
sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
archives = sorted(dest.glob(f"CJKFont1-{version}-r{revision}-*.zip"))
assert len(archives) == 16, [p.name for p in archives]


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


checks = dest / f"Multipart-r{revision}-SHA256SUMS"
checks.write_text("".join(f"{digest(p)}  {p.name}\n" for p in archives))


def details():
    return json.loads(
        subprocess.check_output(
            ["gh", "release", "view", tag, "--json", "assets,body"], text=True
        )
    )


release = details()
existing = {x["name"]: x.get("digest") for x in release["assets"]}
for path in [*archives, checks]:
    if path.name in existing:
        remote_digest = existing[path.name]
        if not remote_digest:
            with tempfile.TemporaryDirectory() as tmp:
                subprocess.run(
                    [
                        "gh",
                        "release",
                        "download",
                        tag,
                        "--pattern",
                        path.name,
                        "--dir",
                        tmp,
                    ],
                    check=True,
                )
                remote_digest = "sha256:" + digest(Path(tmp) / path.name)
        if remote_digest != "sha256:" + digest(path):
            raise ValueError(
                "An asset with different contents already exists: " + path.name
            )
    else:
        subprocess.run(["gh", "release", "upload", tag, str(path)], check=True)
repo = os.environ["GH_REPO"]
mark = f"<!-- multipart-r{revision} -->"
body = details()["body"]
if mark not in body:
    with tempfile.TemporaryDirectory() as tmp:
        notes = Path(tmp) / "notes.md"
        notes.write_text(
            body.rstrip()
            + f"\n\n{mark}\n### Named multipart formats, revision {revision}\n\n"
            "The static downloads cover the nine existing development faces. KX Sans, Serif and Sans Mono have CFF2 and TrueType variable editions. "
            "The Android downloads include TTC and WOFF2 collections. The pixel study includes hand-drawn 8, 10 and 12 px BDFs and embedded native strikes. "
            f"[Format guide, coverage and source for these assets](https://github.com/{repo}/tree/{sha}/work/formats).\n"
        )
        subprocess.run(
            ["gh", "release", "edit", tag, "--notes-file", str(notes)], check=True
        )
