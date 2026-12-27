#!/usr/bin/env bash
# Publish an immutable, checksummed prerelease from an already verified dist/.
set -euo pipefail
tag=$1
title=$2
test "$GITHUB_REPOSITORY" = c933103/cjkfont1
test "$GITHUB_REF" = refs/heads/main
test -s notes.md
(cd dist && sha256sum *.zip > SHA256SUMS)
if gh release view "$tag" >/dev/null 2>&1; then
  echo "Refusing to replace an existing release $tag"
  exit 1
fi
gh release create "$tag" --target "$GITHUB_SHA" --draft --prerelease --title "$title" --notes-file notes.md
gh release upload "$tag" dist/*
gh release view "$tag" --json assets,isDraft,isPrerelease > uploaded.json
python - <<'PY'
from pathlib import Path
from hashlib import file_digest
import json
r = json.loads(Path("uploaded.json").read_text())
assert r["isDraft"] and r["isPrerelease"]
assets = {a["name"]: a for a in r["assets"]}
assert set(assets) == {p.name for p in Path("dist").iterdir()}
for name, a in assets.items():
    path = Path("dist") / name
    assert a["state"] == "uploaded" and a["size"] == path.stat().st_size
    with path.open("rb") as f:
        assert a["digest"] == "sha256:" + file_digest(f, "sha256").hexdigest(), name
print("Confirmed SHA-256 for", len(assets), "remote assets")
PY
gh release edit "$tag" --draft=false --prerelease
gh release view "$tag" --json url,isDraft,isPrerelease,assets --jq '{url,isDraft,isPrerelease,count:(.assets|length)}'
