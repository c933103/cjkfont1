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
    def test_strict_mono_goal(self):
        goals = [r for r in rows("targets.tsv") if r["key"] == "mono-grid"]
        goal, = goals
        matrix = (DATA / "release-matrix.md").read_text(encoding="utf-8")
        table = matrix.split("## Outline styles × editions")[1].split("### Private-use")[0]
        header, _, *styles = [[v.strip() for v in line.strip("|").split("|")]
                              for line in table.splitlines() if line.startswith("|")]
        mono, = [row for row in styles if row[0] == "Sans Mono"]
        primary = sum(len(mono[header.index(r)].split("+"))
                      for r in "JP JP-N KR SC TC HK MO KX".split())
        self.assertEqual((goal["phase"], goal["unit"]), ("engineering", "primary static selections"))
        self.assertEqual((int(goal["low"]), int(goal["high"])), (2 * primary, 2 * primary))
        self.assertEqual(primary, 12)
        self.assertIn(f"**{(12 + 12 + 2) * primary} primary static selections**", matrix)
        self.assertIn("Replacing the placeholder adds **zero**", matrix)
        self.assertNotIn("336 primary static selections", matrix)

    def test_ordinary_text_defaults(self):
        policy = list(rows("text-defaults.tsv"))
        by_region = {r["edition"]: r for r in policy}
        self.assertEqual(len(policy), 8)
        self.assertEqual(set(by_region), set("JP JP-N KR SC TC HK MO KX".split()))
        self.assertEqual(by_region["SC"]["covers"], "CN SG MY")
        for region, r in by_region.items():
            corner = region in {"JP", "JP-N", "KR", "SC"}
            self.assertEqual(r["horizontal_marks"], "lower left" if corner else "centre")
            self.assertEqual(r["vertical_marks"], "upper right" if corner else "centre")
            for axis in ("horizontal", "vertical"):
                self.assertEqual(r[axis + "_kana"], "full em")
                self.assertEqual(r[axis + "_spacing"] == "preserve", region in {"KR", "TC", "MO", "KX"})
            if region in {"HK", "JP", "JP-N", "SC"}:
                self.assertIn("line", r["horizontal_spacing"])
                self.assertIn("column", r["vertical_spacing"])
        for key in ("horizontal_spacing", "vertical_spacing"):
            self.assertEqual(by_region["JP"][key], by_region["JP-N"][key])
        self.assertIn("half-em", by_region["SC"]["horizontal_spacing"])
        self.assertNotIn("half-em", by_region["SC"]["vertical_spacing"])

    def test_korean_mono_references(self):
        seen = set()
        for r in rows("../korean-mono.tsv"):
            name, weight = r["font"], r["weight"]
            self.assertNotIn((name, weight), seen)
            seen.add((name, weight))
            em = int(r["upem"])
            preview = name.startswith("CJKFont1")
            self.assertEqual((r["ascii_count"], r["modern_count"]), ("95", "11172"))
            self.assertEqual(int(r["space"]), em // 2)
            self.assertEqual(r["space"], r["ascii_width"])
            self.assertEqual(int(r["modern_width"]), 920 if preview else em)
            self.assertEqual(r["wide_marks"].split(), [str(em)] * 4)
            self.assertEqual(int(r["vertical_metrics"]), int(preview))
            self.assertEqual(int(r["library_ko"]), 5100 if preview else 11 * em // 2)
            self.assertEqual(int(r["sentence_ko"]), 12040 if preview else 13 * em)
            if name.startswith(("D2Coding", "Galmuri", "CJKFont1")):
                self.assertGreater(int(r["han_basic"]), 0)
                self.assertEqual(int(r["han_width"]), em)
                self.assertEqual(int(r["library_hanja"]), 11 * em // 2)
                self.assertEqual(int(r["sentence_mixed"]), 12760 if preview else 13 * em)
            else:
                self.assertEqual((r["han_basic"], r["han_compat"]), ("0", "0"))
                self.assertEqual((r["han_width"], r["library_hanja"], r["sentence_mixed"]), ("-", "-", "-"))
            if name.startswith("D2Coding"):
                self.assertEqual((r["han_basic"], r["han_compat"]), ("4620", "268"))
                self.assertEqual((r["omega"], r["zhe"]), ("500", "500"))
                self.assertEqual(r["hangul_ink_median"], "820" if weight == "Regular" else "832")
        two_weights = {"CJKFont1 Sans Mono KR 0.113", "D2Coding 1.3.2", "D2Coding 1.4.0",
                       "Nanum Gothic Coding 2.5"}
        regular_only = {"NeoDunggeunmo Code 1.601", *(f"Galmuri Mono {s} 2.40.4" for s in (7, 9, 11))}
        self.assertEqual(seen, {(n, "Regular") for n in two_weights | regular_only}
                         | {(n, "Bold") for n in two_weights})

    def test_directional_marks_and_spaces(self):
        keys = ("style", "weight", "region", "default")
        samples = {tuple(r[k] for k in keys): r for r in rows("../spacing-runs-0113.tsv")}
        measured = defaultdict(dict)
        for r in rows("../direction-0113.tsv"):
            key = tuple(r[k] for k in keys)
            direction = r["direction"]
            self.assertNotIn(direction, measured[key])
            measured[key][direction] = r
            self.assertEqual(r["ideographic_space"], "1000")
            self.assertEqual(r["marks"], ".,。，、．：；！？「」")
            for field in ("gids", "advances", "ink_x", "ink_y"):
                self.assertEqual(len(r[field].split()), len(r["marks"]))
            self.assertEqual(r["advances"].split()[2:], ["1000"] * 10)
            if direction == "ttb":
                self.assertEqual(r["word_space"], "1000")
                self.assertEqual(r["advances"].split()[:2], ["1000", "1000"])
                if r["region"] in {"SC", "KR"}:
                    self.assertGreater(min(map(int, r["ink_x"].split()[6:10])), 650)
            elif r["region"] == "KR":
                self.assertEqual(r["word_space"], samples[key]["ko_space"])
                self.assertEqual(r["advances"].split()[:2], [samples[key]["ko_period"], samples[key]["ko_comma"]])
        self.assertEqual(set(measured), set(samples))
        for key, both in measured.items():
            self.assertEqual(set(both), {"ltr", "ttb"})
            h, v = both["ltr"], both["ttb"]
            changes = "".join(c for c, a, b in zip(h["marks"], h["gids"].split(), v["gids"].split()) if a != b)
            expected = {"JP": "。，、．：「」", "KR": "。，、．：；！？「」", "SC": "。，、．：；！？「」"}
            self.assertEqual(changes, expected.get(key[2], "「」"), key)

    def test_spacing_runs(self):
        selections = set()
        for r in rows("../spacing-runs-0113.tsv"):
            style, weight, region, mode = (r[k] for k in ("style", "weight", "region", "default"))
            selection = style, weight, region, mode
            self.assertNotIn(selection, selections)
            selections.add(selection)
            h, s = {"Sans": (920, 280), "Serif": (966, 310), "Sans Mono": (920, 500)}[style]
            p = int(r["ko_period"])
            self.assertEqual(r["ko_comma"], r["ko_period"])
            self.assertEqual((r["nfd_equal"], r["modern_count"]), ("1", "11172"))
            for col, expected in {
                "modern_ltr": h, "modern_ttb": 1000, "archaic_ltr": h, "ko_space": s,
                "ko_library": 5*h+s, "ko_hanja_library": 5000+s, "unspaced_library": 5000,
                "ko_hangul": 12*h+s+p, "ko_mixed": 9000+3*h+s+p, "ko_hanmun": 9000+s+p,
                "ko_student": 8*h+2*s+p, "ko_mixed_student": 4000+4*h+2*s+p,
                "tc_student": 6000, "jp_student": 8980 if style == "Serif" else 9000,
                "jp_no_kern": 9000, "ko_ascii": 2000+p, "ko_wide": 3000,
                "ko_ascii_spaced": 2000+p+s, "ko_wide_spaced": 3000+s,
                "kana": 5960 if style == "Serif" else 6000, "kana_no_kern": 6000,
                "kana_v": 6000, "single": 3000, "single_halt": 2500, "single_chws": 3000,
                "single_palt": 3000 if style == "Sans Mono" else 2500,
                "sequence": 5000, "sequence_v": 5000, "sequence_chws": 5000, "sequence_vchw": 5000,
                "sequence_palt": 5000 if style == "Sans Mono" else 3500,
                "sequence_vpal": 5000 if style == "Sans Mono" else 3500,
            }.items():
                self.assertEqual(int(r[col]), expected, (selection, col))
            self.assertEqual(r["kana"], r["kana_pwid"])
            self.assertEqual(r["kana"] == r["kana_palt"], style == "Sans Mono")
            self.assertEqual(r["kana_v"] == r["kana_vpal"], style == "Sans Mono")
        self.assertEqual(selections, {(style, weight, region, mode)
                         for style in ("Sans", "Serif", "Sans Mono") for weight in ("Regular", "Bold")
                         for mode, regions in (("conventional", "JP KR SC TC MO HK KX"),
                                               ("name-title-mark", "SC TC MO HK"))
                         for region in regions.split()})

    def test_punctuation_position_and_selectors(self):
        contexts = {
            "KR": ["ko", "ko-Hani", "lzh", "lzh-KR", "zh-TW"],
            "SC": ["zh-CN", "zh-SG", "zh-MY"], "HK": ["zh-HK"], "MO": ["zh-MO"],
            "TC": ["zh-TW"], "JP": ["ja"], "KX": ["und"],
        }
        keys = ("style", "weight", "region", "default")
        expected = set()
        for sample in rows("../spacing-runs-0113.tsv"):
            region = sample["region"]
            for language in contexts[region]:
                for script in (("Hani", "Hang") if language == "ko" else ("Hani",)):
                    for direction in ("ltr", "ttb"):
                        expected.add((*[sample[k] for k in keys], language, script, direction))
        seen = defaultdict(dict)
        for r in rows("../punctuation-0113.tsv"):
            context = tuple(r[k] for k in (*keys, "language", "script", "direction"))
            sel = r["selector"]
            self.assertNotIn(sel, seen[context])
            self.assertEqual(r["marks"], "。，、．")
            self.assertEqual(r["advances"], "1000 1000 1000 1000")
            for field in ("mark_gids", "ink_x", "ink_y"):
                self.assertEqual(len(r[field].split()), 4)
                self.assertGreater(min(map(int, r[field].split())), 0)
            centered = r["language"] in {"zh-HK", "zh-MO", "zh-TW", "lzh", "lzh-KR", "und"}
            xy = tuple(zip(map(int, r["ink_x"].split()), map(int, r["ink_y"].split())))
            for x, y in xy:
                if sel == "FE01" or (sel == "base" and centered):
                    self.assertTrue(400 < x < 600 and 400 < y < 600, context)
                elif r["direction"] == "ltr":
                    self.assertTrue(x < 350 and y > 650, context)
                else:
                    self.assertTrue(x > 650 and y < 350, context)
            seen[context][sel] = int(r["first_gid"])
        self.assertEqual(set(seen), expected)
        for context, first in seen.items():
            self.assertEqual(set(first), {"base", "FE00", "FE01"})
            self.assertEqual(len(set(first.values())), 1)
            self.assertGreater(first["base"], 0)
            if context[2] == "KR" and context[4:6] == ("ko", "Hani"):
                other = seen[(*context[:4], "lzh-KR", *context[5:])]
                self.assertNotEqual(first["base"], other["base"])

    def test_regular_width_samples(self):
        seen = defaultdict(set)
        for r in rows("../widths-0113.tsv"):
            name, group = r["selection"], r["group"]
            self.assertNotIn(group, seen[name])
            seen[name].add(group)
            self.assertEqual(r["upem"], "1000")
            for column in ("default", "palt", "pwid", "halt", "region_default"):
                self.assertEqual(len(r[column].split()), len(r["sample"]))
            if group in ("Han", "kana", "CJK"):
                self.assertEqual(set(r["default"].split()), {"1000"})
            if group == "kana":
                self.assertEqual(r["default"] == r["palt"], " Mono " in name)
            if group == "Hangul":
                self.assertEqual(r["all_Hangul_unique"], "966" if " Serif " in name else "920")
            if group == "Cyrillic":
                self.assertEqual([r[k + "_changes"] for k in ("bg", "sr", "mk")], ["0"] * 3)
            if " Mono " in name and group in ("Greek", "Cyrillic"):
                self.assertEqual(len(set(r["default"].split())), 2)
        self.assertEqual(len(seen), 33)
        for groups in seen.values():
            self.assertEqual(groups, {"Latin", "Greek", "Cyrillic", "Han", "kana", "CJK", "Hangul", "ASCII"})

    def test_standard_first(self):
        goals = {r["key"]: r for r in rows("targets.tsv")}
        target = next(r for r in rows("../full-unicode-dev.tsv") if r["group"] == "text")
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

    def test_full_unicode_counts(self):
        prior = set()
        for version, total, svs in (("18.0.0", 172376, 1437), ("dev", 174427, 1445)):
            groups = {}
            for r in rows(f"../full-unicode-{version}.tsv"):
                key = r["group"], r["selector"]
                self.assertNotIn(key, groups)
                values = set(expand(r["inclusive_hex_ranges"]))
                self.assertEqual(len(values), int(r["count"]))
                groups[key] = values
            text, layout, controls = (groups[key, "-"] for key in ("text", "layout", "controls"))
            self.assertEqual((len(text), len(layout), len(controls)), (total, 432, 65))
            self.assertEqual(len(text | layout | controls), total + 432 + 65)
            self.assertFalse(any(private(cp) or 0xD800 <= cp <= 0xDFFF or
                                 0xFDD0 <= cp <= 0xFDEF or cp % 65536 >= 65534
                                 for cp in text | layout | controls))
            self.assertTrue(prior <= text)
            prior = text
            self.assertTrue({0x180B, 0x180C, 0x180D, 0x180F, 0xFE0F, 0xE01EF} <= layout)
            self.assertTrue({0x0627, 0x0915, 0x13000, 0x1D11E, 0x1F600, 0x3D000} <= text)
            self.assertEqual(sum(len(v) for (k, _), v in groups.items() if k == "SVS"), svs)
            self.assertEqual(groups["presentation", "FE0E"], groups["presentation", "FE0F"])
            self.assertEqual(len(groups["presentation", "FE0E"]), 371)
            for (_, selector), bases in groups.items():
                if selector != "-":
                    self.assertIn(int(selector, 16), layout)
                    self.assertTrue(bases <= text)

    def test_full_unicode_gaps(self):
        stable = {(r["group"], r["selector"]): set(expand(r["inclusive_hex_ranges"]))
                  for r in rows("../full-unicode-18.0.0.tsv")}
        missing = set()
        mapped = 0
        for r in rows("../full-unicode-0113-gaps.tsv"):
            gap = set(expand(r["missing_ranges"]))
            self.assertEqual(len(gap), int(r["missing"]))
            self.assertEqual(int(r["target"]), int(r["mapped"]) + len(gap))
            self.assertTrue(missing.isdisjoint(gap))
            missing.update(gap)
            mapped += int(r["mapped"])
        self.assertEqual((mapped, len(missing)), (117729, 54647))
        self.assertTrue(missing <= stable["text", "-"])
        self.assertEqual(sum(cp < 65536 for cp in missing), 13168)
        counts = Counter()
        for r in rows("../full-unicode-0113-pairs.tsv"):
            gap = set(expand(r["missing_base_ranges"]))
            target = stable[r["group"], r["selector"]]
            self.assertEqual(len(gap), int(r["missing"]))
            self.assertEqual(len(target), int(r["target"]))
            self.assertEqual(len(target - gap), int(r["mapped"]))
            self.assertEqual(gap, target & missing if r["group"] == "SVS" else target)
            counts[r["group"]] += len(gap)
        self.assertEqual(counts, {"SVS": 374, "presentation": 742})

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

    def test_cns_preserves_unicode(self):
        stable = next(r for r in rows("../targets-18.0.0.tsv") if r["group"] == "text")
        standard = set(expand(stable["inclusive_hex_ranges"]))
        entries = list(rows("cns-reassignments.tsv"))
        by_code = {int(r["scalar"][2:], 16): r for r in entries}
        self.assertEqual(len(entries), len(by_code))
        self.assertEqual(len(by_code), 9)
        self.assertEqual(set(by_code) - standard, {0xFFE80})
        for cp, row in by_code.items():
            self.assertNotEqual(row["CNS_20260318"], row["CNS_20261028"])
            self.assertEqual(row["resolved_by"], "private-profile" if private(cp) else "regional-unicode")
        self.assertEqual(by_code[0x2403D]["CNS_20261028"], "9-7C28")
        self.assertEqual(by_code[0xFFE80]["CNS_20261028"], "10-5952")

    def test_regional_releases(self):
        profiles = list(rows("release-profiles.tsv"))
        editions = defaultdict(list)
        for r in profiles:
            if r["profile"] == "main":
                self.assertEqual((r["distribution"], r["selection"]), ("main", "direct-after-validation"))
            else:
                self.assertEqual((r["distribution"], r["selection"]), ("regional-edition", "named"))
            editions[r["profile"]].append((r["repertoire"], r["edition"], r["unicode_base"],
                                           int(r["PUA_values"])))
        expected = {
            "JP-GJ": [("GJ", "2026-08-18", "JP", 9420), ("Adobe-Japan1", "7", "JP", 5)],
            "TW-CNS": [("CNS", "2026-10-28+2026-03-18", "TC", 20680), ("Adobe-CNS1", "7", "TC", 4818)],
            "SC-GB": [("Adobe-GB1", "6", "SC", 106)],
            "CBETA": [("CBETA", "7b5c279", "TC", 33907)],
            "EACC": [("EACC", "MARC-8", "TC", 61), ("EACC", "retired-2004", "TC", 235)],
            "main": [("Marks", "VS-v2", "inherited", 0)],
        }
        self.assertEqual(set(editions), set(expected))
        for name, entries in expected.items():
            self.assertCountEqual(editions[name], entries, name)

    def test_msarg_registry(self):
        # External reference: https://www.unicode.org/ivd/msarg/MSARG_20201106_154.txt
        # Fingerprint sorted, stripped non-comment registry lines joined by LF
        # without a trailing LF. MSARG combines MB1 and MB2 into MB.
        from hashlib import sha256
        import re

        records = []
        sources = {}
        variants = []
        for r in rows("../../mappings/unicode/mscs.tsv"):
            if not r["selector"].startswith("E01"):
                continue
            name = re.sub("^MB[12]-", "MB-", r["reference"]).replace("-", "_")
            base = r["base"]
            records.append(f'{base} {r["selector"]}; MSARG; {name}')
            if name.startswith("ME_"):
                variants.append(base)
            else:
                self.assertNotIn(base, sources)
                sources[base] = name[:2]
        digest = sha256("\n".join(sorted(records)).encode("ascii")).hexdigest()
        self.assertEqual(digest, "a7cce0bd805d116d26855786458e7acc662545f6e21eb3beb77374d06406e759")
        self.assertEqual(set(variants), set(sources))
        self.assertEqual(Counter(sources.values()), {"MA": 42, "MB": 17, "MC": 1, "MD": 15})
        self.assertEqual(Counter(sources[b] for b in variants), {"MA": 46, "MB": 17, "MC": 1, "MD": 15})

    def test_macau_release_examples(self):
        # Check the inputs for the visual review, independent of compiled glyph IDs.
        examples = {(r["reference"], r["scalar"], r["base"], r["selector"])
                    for r in rows("../../mappings/unicode/mscs.tsv")
                    if r["base"] in {"237C2", "8534"}}
        self.assertEqual(examples, {
            ("MA-FCF0", "237C2", "237C2", "E0100"),
            ("ME-237C2-001", "-", "237C2", "E0101"),
            ("MA-8F77", "8534", "8534", "E0103"),
            ("ME-8534-001", "-", "8534", "E0104"),
        })

    def test_sans_serif_weight_targets(self):
        doc = (DATA / "release-matrix.md").read_text(encoding="utf-8")
        section = doc.split("### Sans and Serif weight targets", 1)[1].split("\n### ", 1)[0]
        table = list(csv.reader((line for line in section.splitlines() if line.startswith("|")),
                                delimiter="|", skipinitialspace=True))
        header, _, *entries = [[c.strip() for c in row[1:-1]] for row in table]
        self.assertEqual(header, ["Weight", "Sans", "Serif"])
        weights = sorted([*range(100, 901, 100), 50, 350, 950])
        self.assertEqual([int(row[0]) for row in entries], weights)
        preview = {
            "Sans": {100, 300, 350, 400, 500, 700, 900},
            "Serif": {200, 300, 400, 500, 600, 700, 900},
        }
        for value, sans, serif in entries:
            weight = int(value)
            for family, cell in (("Sans", sans), ("Serif", serif)):
                cuts = preview[family]
                expected = "In range" if min(cuts) <= weight <= max(cuts) else "Extend"
                self.assertEqual(cell, "Preview" if weight in cuts else expected, (family, weight))

    def test_pixel_weights_and_condensed(self):
        doc = (DATA / "release-matrix.md").read_text(encoding="utf-8")

        def table(heading):
            section = doc.split(heading, 1)[1].split("\n## ", 1)[0]
            return [[cell.strip() for cell in line.strip("|").split("|")]
                    for line in section.splitlines() if line.startswith("|")][2:]

        styles = table("### Other styles and designs")
        self.assertEqual(sum(row[0] == "Condensed" for row in styles), 1)
        self.assertEqual([(r[0], r[1]) for r in styles if r[0].startswith("Pixel ")],
                         [(f"Pixel {n} px", "Regular 400 only") for n in (8, 10, 12)])
        self.assertEqual([(r[0], r[1]) for r in table("## Pixel designs × formats")],
                         [(f"{n} px", "Regular 400") for n in (8, 10, 12)])

    def test_japanese_defaults(self):
        doc = (DATA / "release-matrix.md").read_text(encoding="utf-8")
        section = doc.split("### Japanese defaults", 1)[1].split("\n### ", 1)[0]
        rows = [[cell.strip() for cell in line.strip("|").split("|")]
                for line in section.splitlines() if line.startswith("|")][2:]
        self.assertEqual([(r[0], r[1].split()[0]) for r in rows],
                         [("JP", "JIS90"), ("JP-N", "JIS2004")])
        self.assertIn("`jp04`", rows[0][3])
        self.assertIn("`jp90`", rows[1][3])

    def test_release_matrix(self):
        # Check each edition against the policy independently of packaging.
        import json
        policy = json.loads((DATA / "name-title-mark-release-policy.json").read_text(encoding="utf-8"))
        eligible = set(policy["eligible_region_ids"])
        bases = {r["profile"]: r["unicode_base"] for r in rows("release-profiles.tsv")
                 if r["profile"] != "main"}
        doc = (DATA / "release-matrix.md").read_text(encoding="utf-8")
        table = doc.split("## Outline styles × editions")[1].split("### Private-use")[0]
        header, _, *styles = [[cell.strip() for cell in line.strip("|").split("|")]
                              for line in table.splitlines() if line.startswith("|")]
        self.assertCountEqual(header[1:], ["JP", "JP-N", "KR", "SC", "TC", "HK", "MO", "KX", *bases])
        self.assertCountEqual([row[0] for row in styles], [
            "Sans", "Serif", "Sans Mono", "Condensed", "Regular Kai", "Maru Gothic", "POP", "Ballpoint handwriting"
        ])
        for row in styles:
            self.assertEqual(len(row), len(header))
            self.assertEqual(row[header.index("MO")], "C+M")
            firm = sum(len(c.split("+")) for c in row[1:] if not c.endswith(" (P)"))
            provisional = sum(len(c.split("+")) for c in row[1:] if c.endswith(" (P)"))
            self.assertEqual((firm, provisional), (17, 4), row[0])
            for edition, cell in zip(header[1:], row[1:]):
                expected = "C+M" if bases.get(edition, edition) in eligible else "C"
                if edition in ("CBETA", "EACC"):
                    expected += " (P)"
                self.assertEqual(cell, expected, (row[0], edition))
        seal = doc.split("## Seal script × historical defaults")[1].split("## Pixel designs")[0]
        tags = [line.split("`")[1] for line in seal.splitlines() if line.startswith("| ") and "zh-x-" in line]
        self.assertEqual(len(tags), 9)
        self.assertEqual(len(set(tags)), 9)
        self.assertEqual(seal.count("| Yes |"), 1)
        self.assertIn("| Qin-standard Small Seal | Yes |", seal)

    def test_eacc_archive(self):
        retired = list(rows("eacc-2004.tsv"))
        current = list(rows("eacc-conflicts.tsv"))
        stable = next(r for r in rows("../targets-18.0.0.tsv") if r["group"] == "text")
        text = set(expand(stable["inclusive_hex_ranges"]))
        codes = {int(r["former_PUA"][2:], 16) for r in retired}
        codes.update(int(r["private_scalar"][2:], 16) for r in current)
        positions = {r["EACC_position"] for r in retired + current}
        self.assertEqual((len(retired), len(codes), len(positions)), (235, 296, 296))
        self.assertTrue(all(map(private, codes)))
        self.assertFalse(codes & text)
        destinations = {int(r["current_Unicode"][2:], 16) for r in retired}
        self.assertEqual(len(destinations), 225)
        self.assertTrue(destinations <= text)
        # Replacing the private input by its current mapping loses these distinctions.
        self.assertEqual({r["EACC_position"] for r in retired if r["current_Unicode"] == "U+53F0"},
                         {"213538", "27605D", "283B7D"})

    def test_eacc_conflicts(self):
        overlaps = list(rows("eacc-conflicts.tsv"))
        self.assertEqual(len(overlaps), 61)
        for key in ("private_scalar", "EACC_position", "Adobe_CNS1_CID"):
            self.assertEqual(len({row[key] for row in overlaps}), 61)
        for row in overlaps:
            self.assertTrue(private(int(row["private_scalar"][2:], 16)))
            self.assertRegex(row["Adobe_nonprivate_same_CID"], r"^U\+[0-9A-F]{4,6}$")
            self.assertFalse(private(int(row["Adobe_nonprivate_same_CID"][2:], 16)))
        example = next(r for r in overlaps if r["private_scalar"] == "U+E8D0")
        self.assertEqual(example["EACC_position"], "212A21")
        self.assertEqual(example["Adobe_nonprivate_same_CID"], "U+28BE7")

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
