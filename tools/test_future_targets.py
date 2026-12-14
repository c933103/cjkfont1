"""Validate the checked-in review queues without downloads or installed fonts."""
from collections import Counter, defaultdict
import csv
from pathlib import Path
import unittest

from audit_regional_mappings import private

DATA = Path(__file__).resolve().parents[1] / "work/reports/future"


def rows(name):
    with (DATA / name).open(encoding="utf-8") as f:
        yield from csv.DictReader(f, delimiter="\t")


def expand(ranges):
    for span in ranges.split():
        bounds = span.split("..")
        yield from range(int(bounds[0], 16), int(bounds[-1], 16) + 1)


class FutureTargets(unittest.TestCase):
    def test_standard_first(self):
        goals = {r["key"]: r for r in rows("targets.tsv")}
        target = next(r for r in rows("../targets-dev.tsv") if r["group"] == "text")
        text = set(expand(target["inclusive_hex_ranges"]))
        self.assertEqual(len(text), int(goals["standard"]["low"]))
        self.assertFalse(any(map(private, text)))
        pairs = {(cp, int(r["selector"], 16)) for r in rows("../ivd-targets.tsv")
                 for cp in expand(r["inclusive_base_ranges"])}
        self.assertEqual(len(pairs), int(goals["registered"]["low"]))
        self.assertTrue(all(cp in text and 0xE0100 <= vs <= 0xE01EF for cp, vs in pairs))
        links = {tuple(int(x, 16) for x in r["Hanyo_Denshi_IVS"].split())
                 for r in rows("gj.tsv") if r["Hanyo_Denshi_IVS"] != "-"}
        self.assertEqual(len(links), 75)
        self.assertTrue(links <= pairs)

    def test_japanese_editions(self):
        gj = list(rows("gj.tsv"))
        self.assertEqual([r["ID"] for r in gj], [f"GJ{i:06d}" for i in range(1, 9421)])
        self.assertEqual(len({r["official_PUA"] for r in gj}), 9420)
        self.assertTrue(all(0x100000 <= int(r["official_PUA"][2:], 16) <= 0x10FFFD for r in gj))
        self.assertEqual(gj[6761]["official_PUA"], "U+10C27F")
        self.assertEqual({r["registry_ID"] for r in gj[:9175]}, {"-"})
        self.assertEqual(len({r["registry_ID"] for r in gj[9175:]} - {"-"}), 245)
        self.assertEqual(len({r["MJ_ID"] for r in rows("mj-legacy.tsv")}), 19)

    def test_review_counts(self):
        screen = {r["source"]: r for r in rows("screen.tsv") if r["group"] != "extended"}
        records, names, by_source = {}, set(), defaultdict(set)
        for group in {r["group"] for r in screen.values()}:
            for row in rows(group.lower() + ".tsv"):
                key = row["record_hash"]
                self.assertRegex(key, r"^[0-9a-f]{24}$")
                self.assertNotIn(key, records)
                self.assertIn(row["also_MJ_or_generic"], {"yes", "no"})
                records[key] = row["also_MJ_or_generic"]
                for token in row["source_names"].split():
                    source, name = token.split("/")
                    self.assertIn(source, screen)
                    self.assertNotIn(name, names)
                    names.add(name)
                    by_source[source].add(key)
        self.assertEqual((len(names), len(records)), (62142, 49815))
        other = list(rows("other.tsv"))
        self.assertEqual(len({(r["source"], r["ID"]) for r in other}), len(other))
        self.assertEqual(Counter(r["reason"] for r in other), {
            "unscreened": 31407, "unresolved": 36, "ambiguous": 875,
            "supplement-scalar": 748, "supplement-suffix": 253, "supplement-blank": 2772})
        self.assertEqual(Counter(r["source"] for r in other if r["reason"] == "unscreened"),
                         {"GJ": 2706, "CNS": 17294, "CBETA": 11407})
        unresolved = Counter(r["source"] for r in other if r["reason"] == "unresolved")
        self.assertEqual(sum(int(r["IDs"]) for r in screen.values()), 251924)
        for src, r in screen.items():
            self.assertEqual(int(r["IDs"]), sum(int(r[k]) for k in
                             ("scalar", "regional", "IVS", "SVS", "unresolved", "review_IDs")))
            self.assertEqual(unresolved[src], int(r["unresolved"]))
            self.assertEqual(len(by_source[src]), int(r["distinct_review"]))
            self.assertEqual(sum(records[h] == "no" for h in by_source[src]), int(r["after_MJ_and_generic"]))
        low = sum(v == "no" for v in records.values()) + len(other)
        high = len(records) + len(other)
        goals = {r["key"]: (int(r["low"]), int(r["high"])) for r in rows("targets.tsv")}
        for k, delta in (("named", 0), ("grouped", 50000 - 9175), ("ungrouped", 150000 - 9175)):
            self.assertEqual(goals[k], (low + delta, high + delta))

    def test_complementary_cbeta_sets(self):
        # One CBETA font must never have to choose between two of its own IDs.
        conflicts = Counter()
        for row in rows("collisions.tsv"):
            owners = [item.split("/") for item in row["assignments"].split()]
            cbeta = [key for src, key in owners if src in ("CBETA-7b5c279", "Sanskrit-7b5c279")]
            if not cbeta:
                continue
            self.assertEqual(len(cbeta), 1, row["scalar"])
            family = cbeta[0][:2]
            other = "CNS-20261028" if family == "CB" else "GJ-20260818"
            self.assertIn(other, {src for src, key in owners})
            conflicts[family] += 1
        self.assertEqual(conflicts, {"CB": 1763, "SD": 285, "RJ": 31})

    def test_collision_ownership(self):
        data = list(rows("collisions.tsv"))
        pairs = {r["scalar"]: r["assignments"].split() for r in data}
        self.assertEqual(len(data), len(pairs))
        self.assertEqual(len(pairs), 2079)
        gj = {r["official_PUA"]: r["ID"] for r in rows("gj.tsv")}
        for code, ids in pairs.items():
            self.assertTrue(private(int(code[2:], 16)))
            self.assertEqual(len({i.split("/")[0] for i in ids}), 2)
            if code in gj:
                self.assertIn("GJ-20260818/" + gj[code], ids)
        self.assertEqual(len(gj.keys() & pairs.keys()), 316)
        self.assertEqual(pairs["U+F0001"], ["CBETA-7b5c279/CB00001", "CNS-20261028/19-2122"])
        self.assertEqual(pairs["U+107A42"], ["GJ-20260818/GJ009244", "Sanskrit-7b5c279/SD-DA42"])


if __name__ == "__main__":
    unittest.main()
