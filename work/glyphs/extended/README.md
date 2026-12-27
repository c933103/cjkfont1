# Additional Han and Hong Kong masters

The [encoding links](../../mappings/unicode/README.md) are independent of these drawings. Keep each existing ID when changing the shape of a component. Allocate new IDs above g00171051 for independent variants. The collection builder assigns its own glyph IDs.

## Hong Kong and Macao

- g00012468–g00012476 use the nine phonetic outlines in each local Latin variable subset. The build instantiates the matching weight. The Mono master also fits the 500-unit cell. The original [Google Fonts](https://github.com/google/fonts/tree/main/ofl) variable fonts and subsets are under [OFL 1.1](NotoLatin-LICENSE.txt). The subsets retain the weight and width axes and omit hinting and layout.
- g00012477–g00012478 use the two H-column compositions in [reference.py](reference.py). They take the isolated mouth from the same weight of HK 咖 in Sans and HK 嘯 in Serif. The right sides come from HK 騎 and 殊. The two mouth positions use the [HKSAR reference drawings on page 2](https://www.unicode.org/L2/L2021/21159-irgn2507-hksar-ext.pdf). The build tests the white gap between the components.
- g00012479–g00012905 address the 427 named Han forms in [mscs.tsv](mscs.tsv). [Hei_MSCS.ttf](https://ga.gov.mo/macao-ga-portal/_spaces/DAGE/2025/02/Hei_MSCS.ttf) is the original Macao government reference master. The builder decomposes the selected contours, scales the 1024-unit em to 1000 and raises the origin by 20 units. Keep this interim weight identifiable during style review. The test compares each exported reference with the original at 192 ppem.

| Latin source in google/fonts/ofl | SHA-256 before subsetting |
| --- | --- |
| notosans/NotoSans[wdth,wght].ttf | bfb7bb691513f12e734dc346c03a03f784912432d7e3fa8e56efcf906fe86b3d |
| notosansmono/NotoSansMono[wdth,wght].ttf | 2cb2adb378a8f574213e23df697050b83c54c27df465a2015552740b2769a081 |
| notoserif/NotoSerif[wdth,wght].ttf | 4d8e6761424656867019081a1a01336f3cb086982682698714054fc33f782713 |

## Editable stroke sources

The compressed UTF-8 table [strokes.tsv.xz](strokes.tsv.xz) contains 142,950 drawings and dependencies, g00012906–g00155855. Each row holds the permanent ID, source component name and KAGE skeleton. Component references use the source name including any explicit version. The source names preserve provenance and internal references. Only the separate mapping table determines text access.

The [GlyphWiki dump](https://glyphwiki.org/dump.tar.gz) dated 2026-12-14 UTC has SHA-256 `2752d3274bf952cb5c72bb4cdbabffe80b93942f6bf32e5e89478c8c8c4bc4be`. The rolling archive changes. The checked-in subset includes the transitive component closure from dump_newest_only.txt and the requested revisions from dump_all_versions.txt. Untransformed whole-glyph aliases resolve to the referenced form. See the [data license](GlyphWiki-LICENSE.txt).

To inspect the editable source from this directory, run `xz -dc strokes.tsv.xz > strokes.tsv`. After editing, run `xz -6c strokes.tsv > strokes.tsv.xz` and remove the temporary plain copy. Keep the tab-separated header. [strokes.cjs](strokes.cjs) checks component references and draws the requested IDs with [KAGE](https://github.com/kurgm/kage-engine) in Gothic or Mincho, adjusting the stroke widths for weight and density. It normalizes the winding of filled strokes and writes unhinted quadratic contours with OVERLAP_SIMPLE.

A regional skeleton is a candidate for review. The compiler has no automatic evidence for a historical Kangxi selection. No private mapping follows from a component name.

## Selector drawing sources for 0.112

[variants.tsv.xz](variants.tsv.xz) adds 11,850 unencoded sources and dependencies, g00155856–g00167705, with the same three columns as the original stroke bank. The [separate inventory](../../mappings/unicode/ivs-gaps.tsv) controls which of them have selector mappings. A held candidate can be edited without activating it. Never renumber a form when changing a mapping.

The [GlyphWiki dump](https://glyphwiki.org/dump.tar.gz) dated 2026-12-16 UTC has SHA-256 `1b430fc71766d5481dc9855a212a7799c6a0a4d3114ca8e13489f6297e6bdf42`. Its license is byte-identical to [GlyphWiki-LICENSE.txt](GlyphWiki-LICENSE.txt). The importer retains the 0.111 definition for any existing component name, including u5e73-k, and adds only missing names or revisions. Both banks are checked in. The rolling upstream archive is needed only to repeat the initial import. Keep the existing form ID table when adding later batches.

The same KAGE engine and weight settings draw all four parts. The first two parts convert quadratic paths to CFF. The last two use the quadratic data directly. Explicit variants have protected addresses outside the ordinary language substitution rules.

## Chart review sources in 0.113

[review.tsv](review.tsv) extends the two compressed banks by 3,330 entries, g00167706 through g00171035. It includes alternatives for comparison, unencoded components and versioned dependencies. The importer preserved all earlier definitions. The GlyphWiki dump from 2026-12-17 UTC has SHA-256 `ab8b623cebaac18cbb172028349e4621338181d2eb560714f154be4285f33ffb`. The optional [review tool](../../unicode/chart_review.py) checks those rows against the archive and its [license](GlyphWiki-LICENSE.txt).

[adjustments.tsv](adjustments.tsv) holds editable changes to the strokes, including separate addresses for drawings that the official chart repeats. [selector_art.py](selector_art.py) supplies the mathematical designs, quotes and zero variants. For Sans, it also replaces one detached stroke of a Noto donor whose two CID outlines are identical. All conversion and drawing happens at the selected weight. The [mapping directory](../../mappings/unicode/README.md#chart-review-in-0113) assigns these sources to sequences.

The reference charts, IPAmj Mincho and image-comparison dependencies are only used during review. No glyphs were copied from them. The normal compiler uses the pinned source files in this repository.
