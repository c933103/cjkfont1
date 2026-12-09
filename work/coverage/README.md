# CJKFont1 v0.102 coverage edition

The goal is 102,999 assigned unified and compatibility ideographs in Unicode 18 for each applicable design and regional selection. This is a development release. The table counts distinct nominal Unicode characters in a single face. An archive, weight, variation selector or second pixel size does not add another character to that face.

| Face | v0.101 Han | v0.102 Han | New Han | Share of target |
|---|---:|---:|---:|---:|
| HK Serif Regular | 30,258 | 30,350 | 92 | 29.466% |
| KX Sans Regular | 30,289 | 30,289 | 0 | 29.407% |
| KX Serif Regular | 30,256 | 30,256 | 0 | 29.375% |
| Regular Kai JP | 45 | 149 | 104 | 0.145% |
| Regular Kai KR | 45 | 149 | 104 | 0.145% |
| Regular Kai SC | 53 | 164 | 111 | 0.159% |
| Regular Kai TC | 57 | 184 | 127 | 0.179% |
| Regular Kai HK | 61 | 195 | 134 | 0.189% |
| Regular Kai KX | 3 | 18 | 15 | 0.017% |
| Pixel HK 8, 10 and 12 px, each | 3 | 422 | 419 | 0.410% |

Across every listed face, the distinct Han repertoire grew from 30,317 to 30,408. Of the 92 HK Serif additions, 91 are new to the project-wide union. The union still lacks 72,591 Han characters.

The cloned HK Serif face already supplied 30,256 of its 30,350 nominal Han. KX Sans and Serif have 30 dictionary-checked mappings per face, comprising 26 Han and four separate radical characters. The rest of their nominal Han counts still include inherited regional defaults. HK/JP/KR/SC/TC Kai additions share drawings only when their complete source CID agrees. The three Pixel editions cover the same 422 characters. Pixel review for the other five regional defaults and the remaining project styles is open. The broader target also includes Han-related signs, scripts and sequences that are outside this Han denominator.

## Downloads and checks

The [GitHub Release](https://github.com/c933103/cjkfont1/releases/tag/v0.102) includes single-face 24-bit OFF5, single-face compatibility OTF, the named full and regional-subset OTF parts, and both static collection layouts. HK Serif OFF5 passes the 16-bit glyph boundary using actual encoded additions. Pixel has its own archive with OFF5, OTF parts and collections, BDF, embedded EBDT/EBLC TTFs, and the editable grids for each native size. The **KX-Regional-Subsets** archive carries all 30 reviewed mappings in named CFF2 and TrueType variable subsets, Google Fonts regional TTFs where applicable, and static weight subsets and collections for Sans, Serif and Sans Mono. The [v0.101 full KX variable, Android, Mono and additional weight packages](https://github.com/c933103/cjkfont1/releases/tag/v0.101) still apply. The new historical checks confirm forms already in the KX Regular outlines. The expanded HK Serif, Kai and Pixel artwork covers the weights in the table.

`COVERAGE.csv` is generated from the built fonts. `MISSING-HAN.csv` gives inclusive hexadecimal ranges for each face. `Glyph-proofs.pdf` shows the new HK Serif and HK Kai drawings, and every native pixel design enlarged. The [project tracker](https://github.com/c933103/cjkfont1/issues/1) covers the remaining styles and regional work.

## Drawing sources and review

* **HK Serif.** Each row of `hk-serif.tsv` identifies a missing character, its two components, and the two donor glyphs in this clone's HK face. Whole contours are translated by the recorded amounts. Widths, heights and stroke weights are preserved. Each final drawing was compared against an independent character image at 96 ppem. The whole-glyph overlap score must reach 0.86 and each half 0.80, with a one-sample tolerance. The 92 accepted drawings were also inspected side by side. The independent witness establishes general structure. HK-specific forms without an H-column witness remain open. Five accepted control reconstructions of existing Noto characters are in `held-out.tsv`, with separate agreement scores against the withheld Noto outlines.
* **Kangxi.** `kx-witnesses.tsv` identifies 15 additional attested default shapes. Each row gives the ordinary Unicode character, Watanabe scan page, exact crop in source pixels, Sans and Serif CIDs and a visible distinguishing feature. Page numbers use the [dictionary viewer](https://www.kangxizidian.com/v3/index2.php?page=185). The scan image for page 185 is [0185.png](https://p.kangxizidian.com/kangxi3/0185.png). The build verifies the CIDs and horizontal and vertical shaping in six language settings. The same 15 attested structures were compared with the Kai drawings before inclusion in KX Kai. Other entries retain their existing review status.
* **Kai.** `kai-hk.tsv` records the source CID and two component boxes of each accepted HK character. `kai-left.txt` contains the narrow brush-stroke designs. The right components use the existing Kai brush masters with local pen weights. Each candidate is matched against its source in the cloned TTC. The 134 assembled characters were inspected alongside that source. The new drawings remain a type-design study.
* **Pixel.** `pixel-components.txt` contains separate integer-cell drawings for 8, 10 and 12 px. `pixel-hk.tsv` identifies 372 compounds and their source CIDs. They accompany 47 newly drawn full-em characters and three existing regional controls. Every final grid must be unique within its face. Both native bitmap exports are decoded with FreeType and compared cell by cell. Pixel equality tests the encoding. Enlarged-form legibility and regional distinctions are separate design questions.

Andrew West's [BabelStone IDS](https://www.babelstone.co.uk/CJK/IDS.TXT) supplied structural descriptions, snapshot SHA-256 `cc2a0a97e6a51ed6ebe59870ef2af66e83f3c3c27387d79b4441bb2d791d78b1`. The [BabelStone Han 16.0.3](https://www.babelstone.co.uk/Fonts/Han.html) comparison font has SHA-256 `d8bb747b3fdccd84a60bd0aa56bb90937270d0bd15f1101cd8f2a5a3709dd0a3`. The font supplies the independent Serif comparison images. All Serif contour donors are from the cloned Noto TTC. The Han range list follows the [pinned Unicode data and baseline calculation](../../tools/coverage_baseline.py).

## Rebuilding

Use Python 3.12 and the package versions in the [release workflow](../../.github/workflows/publish-coverage.yml). Extract the checksum-verified v0.101 Compatibility OTF archive to `input`. Put the six v0.101-r1 KX variable ZIPs in that directory after checking them against Multipart-r1-SHA256SUMS. From the repository root run `python work/coverage/build_release.py input build dist`. The committed recipes suffice for a local build. To repeat the independent Serif comparison, run `select_serif.py` and `confirm_serif.py` with the identified comparison font and IDS snapshot. The two tools accept `--help`. The fonts and their redistribution terms are in the release archives.
