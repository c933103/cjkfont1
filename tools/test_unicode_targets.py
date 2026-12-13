"""Check regenerated snapshots with python tools/test_unicode_targets.py OUTPUT."""
from collections import Counter
import csv
from pathlib import Path
import sys
import unittest

from unicode_targets import LOCK, ROOT, SELECTORS, points

OUT = Path(sys.argv.pop(1))
REPORTS = ROOT / "work/reports"


def rows(name):
    with (OUT / name).open(encoding="utf-8") as f:
        yield from csv.DictReader(f, delimiter="\t")


def expand(s):
    return {x for span in s.split() for x in points(span)}


def groups(version):
    return {r["group"]: expand(r["inclusive_hex_ranges"])
            for r in rows(f"targets-{version}.tsv")}


class Targets(unittest.TestCase):
    def test_reproducible(self):
        for f in ("targets-18.0.0", "targets-dev", "target-changes", "reference-counts",
                  "regional-targets-by-source", "target-regular", "ivd-targets", "legacy-candidates"):
            with self.subTest(filename=f):
                self.assertTrue((OUT / (f + ".tsv")).read_bytes() ==
                                (REPORTS / (f + ".tsv")).read_bytes())

    def test_scope(self):
        old, new = groups("18.0.0"), groups("dev")
        self.assertEqual(len(old["Han"]), 102999)
        self.assertEqual(new["Han"] - old["Han"], expand("2B81F 2FA20..2FA96 2FAA0..2FC16"))
        self.assertTrue(old["text"] <= new["text"])
        self.assertTrue({0x16FE5, 0x16FE6} <= new["text"] - old["text"])
        for g in old, new:
            self.assertTrue(g["upstream"] <= g["text"] | g["layout"])
            self.assertTrue(SELECTORS <= g["layout"])
            self.assertFalse(g["text"] & g["layout"])
            self.assertFalse(g["text"] & expand("D800..F8FF F0000..10FFFF 2FA97 2FC17"))
            self.assertTrue(expand("31EF 1F004 30EDD 30EDE 3D000 18E00") <= g["text"])

    def test_jis(self):
        supported = groups("18.0.0")
        accepted = supported["text"] | supported["layout"]
        for codec in ("euc_jp", "euc_jisx0213", "euc_jis_2004"):
            for prefix in (b"", b"\x8f"):
                for i in range(1, 95):
                    if prefix and codec != "euc_jp" and i not in (1,3,4,5,8,12,13,14,15) and i < 78:
                        continue
                    for j in range(1, 95):
                        try:
                            text = (prefix + bytes([160 + i, 160 + j])).decode(codec)
                        except UnicodeDecodeError:
                            continue
                        self.assertTrue(set(map(ord, text)) <= accepted, (codec, i, j))

    def test_sequences(self):
        compact = {(r["collection"], cp, int(r["selector"], 16)) for r in rows("ivd-targets.tsv")
                   for cp in expand(r["inclusive_base_ranges"])}
        actual = {(r["source"], int(r["base"], 16), int(r["selector"], 16))
                  for r in rows("sequences.tsv") if r["snapshot"] == LOCK["ivd"]}
        self.assertTrue(compact == actual)
        self.assertEqual(len({(c, v) for _, c, v in actual}), 29642)
        self.assertEqual(Counter(k for k, _, _ in actual), {
            "Adobe-Japan1": 14684, "CAAPH": 198, "Hanyo-Denshi": 13045,
            "Moji_Joho": 11392, "KRName": 36, "MSARG": 154})
        self.assertEqual({r["selector"] for r in rows("sequences.tsv")
                          if r["base"] == "16FE6" and r["snapshot"] == "dev"}, {"FE00", "FE01"})

    def test_sources(self):
        irg = {"stable": set(), "draft": set()}
        for r in rows("references.tsv"):
            if r["property"].startswith("kIRG_"):
                for version in irg:
                    if r["status"] in (version, "both"):
                        irg[version].add(int(r["scalar"], 16))
        self.assertTrue(irg["stable"] == groups("18.0.0")["Han"])
        self.assertTrue(irg["draft"] == groups("dev")["Han"])
        self.assertEqual(sum(1 for _ in rows("private-conflicts.tsv")), 2470)
        self.assertTrue(all(r["outside"] == "0" for r in rows("legacy-candidates.tsv")))


if __name__ == "__main__":
    unittest.main()
