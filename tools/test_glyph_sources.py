"""Source editing, mapping and profile selection must remain independent."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from glyph_sources import Master, read_glif, records
from plan_glyphs import PROFILES, cns_records, mapping_index, mappings, plan


class GlyphSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(mappings())
        cls.parts = list(records(PROFILES))

    def test_catalogue(self):
        for style in ("Sans-Regular", "Serif-Regular"):
            with Master(style) as master:
                index = mapping_index(self.rows, master.sources)
                selected, counts = plan(index, self.parts)
                self.assertEqual(dict(selected.get("main", {})), {})
                self.assertEqual(counts["main"]["unlinked"], 0)
                self.assertEqual(counts["EACC"]["unresolved"], 63)
                self.assertEqual(len(selected["CBETA"]), 33907)
                self.assertEqual(len(selected["JP-GJ"]), 9425)
                self.assertEqual(len(selected["SC-GB"]), 106)
                self.assertEqual(counts["TW-CNS"]["unlinked"], 20680)
                self.assertEqual(selected["EACC"][0xE8D0]["forms"], "-")
                self.assertNotEqual(selected["TW-CNS"][0xE8D0]["forms"], "-")
                self.assertNotEqual(selected["TW-CNS"][0xE76C]["forms"],
                                    selected["SC-GB"][0xE76C]["forms"])
                self.assertEqual(len(selected["SC-GB"][0xE843]["forms"].split()), 2)

    def test_remap_and_rebundle_without_editing(self):
        row = next(r for r in self.rows if r["position"] == "name.initial")
        with Master("Sans-Regular") as master:
            form = row["forms"]
            before = master.export(form)
            changed = dict(row, scalar="U+FDE01")
            links = mapping_index([changed], master.sources)
            part = dict(profile="fixture", repertoire="Marks", edition="v1", PUA_values="1")
            result, _ = plan(links, [part])
            self.assertEqual(set(result["fixture"]), {0xFDE01})
            self.assertEqual(master.export(result["fixture"][0xFDE01]["forms"]), before)
            self.assertNotIn("<unicode", before)
            self.assertNotIn("<unicode", master.export(row["vertical"]))

    def test_aliases_keep_original_positions(self):
        with Master("Serif-Regular") as master:
            index = mapping_index(self.rows, master.sources)
            eacc = index["EACC", "retired-2004"]
            three = [eacc[cp] for cp in (0xE900, 0xE916, 0xE91C)]
            self.assertEqual(len({r["position"] for r in three}), 3)
            self.assertEqual(len({r["forms"] for r in three}), 1)

    def test_reject_conflicts_and_dangling_references(self):
        rows = [r for r in self.rows if r["scalar"] == "U+E76C"]
        with Master("Sans-Regular") as master:
            links = mapping_index(rows, master.sources)
            parts = [dict(r, profile="mixed") for r in self.parts
                     if r["repertoire"] in ("Adobe-GB1", "Adobe-CNS1")]
            with self.assertRaisesRegex(ValueError, "conflicting"):
                plan(links, parts)
            for invalid in ([rows[0]] * 2, [dict(rows[0], forms="g99999999")],
                            [dict(rows[0], scalar="U+20AC")]):
                with self.assertRaises(ValueError):
                    mapping_index(invalid, master.sources)

    def test_unmapped_art_and_components(self):
        with TemporaryDirectory() as tmp:
            art = Path(tmp)
            (art / "masters.tsv").write_text("master\tupem\nProof\t1000\n")
            folder = art / "Proof"
            folder.mkdir()
            base, composite = "g00000001", "g00000002"
            with Master("Sans-Regular") as master:
                (folder / f"{base}.glif").write_text(master.export(base))
            path = folder / f"{composite}.glif"
            for target in (base, composite, "g99999999"):
                path.write_text(f'<glyph name="{composite}" format="2"><outline>'
                                f'<component base="{target}"/></outline></glyph>')
                with Master("Proof", art) as master:
                    if target == base:
                        self.assertEqual(master.check(), 2)
                    else:
                        with self.assertRaisesRegex(ValueError, "component"):
                            master.check()

    def test_forbid_encoding_in_art(self):
        with Master("Sans-Regular") as master:
            key = "g00000002"
            linked = master.export(key).replace("<outline>", '<unicode hex="0041"/><outline>')
            with self.assertRaisesRegex(ValueError, "embedded encoding"):
                read_glif(key, linked)

    def test_historical_alternate(self):
        old = {"9-7C28": 0xFFE80, "10-5952": 0x2403D, "old": 0xFFC8C}
        new = {"10-5952": 0xFFE80, "9-7C28": 0x2403D}
        result = {r["scalar"]: r["position"] for r in cns_records(old, new)}
        self.assertEqual(result, {"U+FFE80": "10-5952 (March alternate 9-7C28)", "U+FFC8C": "old"})


if __name__ == "__main__":
    unittest.main()
