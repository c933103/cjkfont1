# CJKFont1 Marks • Experimental PUA 1

Use this separate font family for Chinese proper names (專名號) and wavy book titles (書名號甲式). These six static Regular faces derive from the original Sans and Serif collections in this repository, with HK, TC and SC defaults. They do not include the expanded v0.103 repertoire, variable masters, or OFF5 builds. The ordinary project fonts keep their existing mappings.

## Try it

Extract the archive, open encoder.html and enter `[李白][杜甫]{史記}{漢書}`. The encoder preserves the four separate spans. If your browser blocks local fonts, install the desired OTF and reload. Apply that same CJKFont1 Marks family when pasting. Keep the bracketed source for editing. The square brackets and braces are input delimiters only. Text outside them is preserved. This version handles full-em Han names and titles, including a variation selector immediately following a base.

| Mark | Initial | Medial | Final | Isolated |
| --- | --- | --- | --- | --- |
| Proper name | U+103D68 | U+103D69 | U+103D6A | U+103D6B |
| Book title | U+103D6C | U+103D6D | U+103D6E | U+103D6F |

Insert one private-use character after each marked ideograph and any variation selector. Use the isolated form for a one-character span. The eight characters have zero advance in these fonts. Each draws back over the preceding em. Horizontal lines sit below the characters. In upright vertical text, OpenType vert or vrt2 selects the left-side forms. The waves repeat twice per em.

The default shortens every outer end by 0.07 em. Adjacent names or titles therefore have a 0.14 em gap even when the application splits them into several shaping runs. This also trims exposed ends. For engines that shape the complete text together, enable stylistic set 1 (ss01) to keep exposed ends full-length and trim only facing ends. Disable it if the application splits runs. See [W3C Chinese layout requirements, section 5.6.1](https://www.w3.org/TR/clreq/#handling_interlinear_punctuation).

These are Unicode private-use characters with general category Co. They do not acquire Unicode combining or line-break properties from a font. Keep each base, selector and mark together in layout. Avoid tracking, justification that spreads characters and mixed fonts. Editors may break before a mark, treat deletion and search differently, or display unrelated glyphs. For exchange outside this experiment, retain the original text and span boundaries. Do not strip this range from arbitrary documents.

## Collision checks

The pinned inputs in sources.json cover Taiwan's CNS plane 15 mapping (2026-03-18 mirror), Japanese DWPI 4.10 and DWPIex 1.20 tables via tofurengo, CBETA gaiji and Sanskrit mappings, and six Adobe UTF-32 CMaps for CNS1, GB1, Japan1, KR and Korea1. The source collections are also checked before modification. For example, the rejected U+104B68–U+104B6F range clashes with CBETA. The eight chosen values fall in a gap in the checked GJ data. No part of plane 16 is guaranteed free of other private assignments.

The checks are limited to these snapshots. They do not cover every privately circulated East Asian font, local gaiji file or future official GJ revision. Before extending deployment, refresh the sources and compare any site-specific mappings. If a collision appears, stop distribution of that revision, choose a new versioned assignment and convert only explicitly identified Marks documents. Keep conflicting profiles separate.

## Build and check

From the project root use Python 3.12 with fontTools 4.61.1, system libharfbuzz.so.0 and Pillow with RAQM. Run `sh work/marks/build.sh build/marks build/mapping-cache`. The first run downloads each pinned source as data and checks its Git blob hash. An offline cache uses the blob hashes as filenames. The build rejects conflicting assignments, verifies nominal and variation mappings by CID, shapes both directions with and without ss01, and measures rendered gaps and continuity at 100 pixels per em. Run verification with Python assertions enabled.

The source collections already have 65,535 glyphs. The build retains the complete mapped repertoire and reachable layout glyphs, then allocates unused CIDs to the marks. Internal glyph indices can change. The fonts retain the source copyright notices and are distributed under the SIL Open Font License 1.1.
