"""Archive one successful Unicode build. No rebuilding or execution of artifact code."""
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

REPO = "c933103/cjkfont1"
BASE = Path("CJKFont1/Unicode")
PACKAGES = Path("packages")
COMMON = ("Regular", "Bold", "Light", "Medium", "Black")
WEIGHTS = {"Sans": ("Thin", "DemiLight", *COMMON), "Serif": ("ExtraLight", "SemiBold", *COMMON)}
NOTICES = {"INSTALL.txt", "NOTICE.txt", "UNICODE-LICENSE.txt", "NotoLatin-LICENSE.txt",
           "GlyphWiki-LICENSE.txt"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"]))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_once(path, data):
    if path.exists():
        require(path.read_bytes() == data, f"Refusing to change {path}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def copy_weight(archive, folder, expected):
    family, weight = expected["family"], expected["weight"]
    files = {f"CJKFont1{kind}{family}-{weight}.ttc": expected[key]
             for kind, key in (("Unicode", "sha256"), ("Han", "han_sha256"))}
    notices = NOTICES | {f"{family}-LICENSE.txt"}
    with ZipFile(archive) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) and set(names) == set(files) | notices | {"coverage.tsv"},
                f"Unexpected files in {archive}: {names}")
        require(all(entry.file_size < 100 * 1024**2 for entry in z.infolist()), "Oversized member")
        rows = list(csv.DictReader(io.StringIO(z.read("coverage.tsv").decode()), delimiter="\t"))
        require(rows == [expected], f"Coverage mismatch for {archive}: {rows} versus {expected}")
        for name, sha in files.items():
            data = z.read(name)
            require(data.startswith(b"ttcf") and hashlib.sha256(data).hexdigest() == sha,
                    f"Collection mismatch: {name}")
            write_once(folder / family / name, data)
            print(f"{name} {len(data):,} bytes {sha}", flush=True)
        for name in notices:
            write_once(folder / name, z.read(name))


def checksums(root, paths):
    data = "".join(f"{digest(p)}  {p.relative_to(root)}\n" for p in sorted(paths))
    write_once(root / "SHA256SUMS", data.encode())


def check_release(version):
    release = api(f"releases/tags/v{version}-unicode")
    require(not release["draft"] and release["prerelease"], "Expected a published preview")
    expected = {p.name: "sha256:" + digest(p) for p in PACKAGES.iterdir()}
    actual = {asset["name"]: asset["digest"] for asset in release["assets"]}
    require(actual == expected, "Release assets differ from the verified set")
    print(f"Verified {len(expected)} published assets")


def publish(version, run, source):
    record = api(f"actions/runs/{run}")
    require(record["path"] == ".github/workflows/unicode-base.yml"
            and record["head_repository"]["full_name"] == REPO and record["head_branch"] == "main"
            and record["event"] in {"push", "workflow_dispatch"}
            and record["head_sha"] == source and record["conclusion"] == "success",
            "Expected a successful main-branch Unicode build at the requested commit")
    build = Path("work/unicode/build.py").read_text()
    require(f'VERSION = "{version}"' in build.splitlines(), "Unexpected source version")
    coverage = Path("work/unicode/coverage.tsv").read_bytes()
    rows = list(csv.DictReader(io.StringIO(coverage.decode()), delimiter="\t"))
    data = {(r["family"], r["weight"]): r for r in rows}
    require(len(data) == len(rows) and set(data) == {(f, w) for f in WEIGHTS for w in WEIGHTS[f]},
            "Incomplete weight inventory")
    artifacts = api(f"actions/runs/{run}/artifacts?per_page=100")
    entries = {a["name"]: a for a in artifacts["artifacts"]}
    require(len(entries) == artifacts["total_count"] == len(data), "Incomplete artifact set")
    folder = BASE / version
    PACKAGES.mkdir(exist_ok=True)
    run_url = f"https://github.com/{REPO}/actions/runs/{run}"
    tag = f"v{version}-unicode"
    release_url = f"https://github.com/{REPO}/releases/download/{tag}"
    repo_url = f"https://github.com/{REPO}/tree/main/{folder}"
    notes = (f"Install **both TTCs** from one family and weight. Each ZIP includes the pair, "
             f"installation instructions, licenses and verification results. "
             f"Sans Regular and Bold also contain Sans Mono.\n\n"
             f"[Individual fonts]({repo_url}) · [Source and limitations](https://github.com/{REPO}/blob/{source}/work/unicode/README.md) "
             f"· [Verified build]({run_url})\n\n"
             "This is a Unicode preview. Regional forms and historical drawings remain under review.\n")
    Path("release-notes.md").write_text(notes)
    lines = [f"# CJKFont1 Unicode {version} preview", "", notes,
             "[Installation](INSTALL.txt) · [Coverage](coverage.tsv) · [File checksums](SHA256SUMS) · [Credits](NOTICE.txt)", "",
             "| Family | Weight | Parts 1 and 2 | Parts 3 and 4 | Download both |",
             "| --- | --- | --- | --- | --- |"]
    for (family, weight), row in data.items():
        item = entries[f"CJKFont1-Unicode-{family}-{weight}"]
        require(not item["expired"], "Source artifact expired")
        archive = PACKAGES / f"CJKFont1-Unicode-{version}-{family}-{weight}.zip"
        with archive.open("wb") as output:
            subprocess.run(["gh", "api", f"repos/{REPO}/actions/artifacts/{item['id']}/zip"],
                           stdout=output, check=True)
        require(item["digest"] == "sha256:" + digest(archive), f"Bad download for {archive}")
        copy_weight(archive, folder, row)
        lines.append(f"| {family} | {weight} | [Unicode]({family}/CJKFont1Unicode{family}-{weight}.ttc) "
                     f"| [Han]({family}/CJKFont1Han{family}-{weight}.ttc) | [ZIP]({release_url}/{archive.name}) |")
    write_once(folder / "coverage.tsv", coverage)
    write_once(folder / "README.md", ("\n".join(lines) + "\n").encode())
    checksums(folder, folder.glob("*/*.ttc"))
    checksums(PACKAGES, PACKAGES.glob("*.zip"))


if __name__ == "__main__":
    request = json.loads(Path(".github/unicode-publication.json").read_text())
    require(re.fullmatch(r"[0-9]+\.[0-9]+", request["version"]), "Bad version")
    require(re.fullmatch("[a-f0-9]{40}", request["source"]), "Bad source")
    require(type(request["run"]) is int and request["run"] > 0, "Bad run ID")
    if sys.argv[1:] == ["--check-release"]:
        check_release(request["version"])
    else:
        publish(**request)
