# CJKFont1 release formats

For [weights by style](../reports/future/release-matrix.md#weights-by-style), [file formats by release](../reports/future/release-matrix.md#font-file-formats) and [how to download and publish](../reports/future/release-matrix.md#release-method), see the release matrix. The development builds below cover different versions and repertoires.

For names that require a particular glyph, check [PUA and IVS support](../PUA-and-IVS.md) before choosing a download. Keep a base and its variation selector in the same font part. The retired Marks v1 PUA prototype is not the release design. Chinese name and title marks use eleven private variation sequences in both font naming variants of every HK/MO/TC/SC style and every layout-capable release format. See the [universal release policy](../reports/future/name-title-mark-release-policy.json). The ordinary unsuffixed and `Name and Title Mark` defaults are both mandatory in eligible releases; a partially verified preview does not fulfill the full release target. Raw BDF has no OpenType shaping and must be accompanied by both layout-capable variants for the same eligible pixel strike.

The [Sans and Serif weight plan](../reports/future/release-matrix.md#sans-and-serif-weight-targets) calls for 12 static cuts per family and a full variable range of 50–950. The ranges below describe earlier builds. Sans Mono remains at 400–700. Condensed is a separate planned style with its own width and weight decisions pending.

For future [Japanese releases](../reports/future/release-matrix.md#japanese-defaults), offer separate JP (JIS90) and JP-N (JIS2004) selections for the same repertoire. Include both in conventional collections and keep the chosen label throughout a multipart fallback list.

The baseline uses 24-bit ISO Open Font Format, fifth edition (OFF5). Each compatibility edition distributes independently named parts. Use the same style and region throughout a font cascade, in ascending part order. Installing a TTC registers the faces it contains. An application may require an explicit fallback list. Install one outline encoding or packaging of a family at a time.

| Deployment | Files in this development release |
| --- | --- |
| Language-specific static CFF OTF | Named parts for HK Serif, KX Sans and Serif, and the six regional Kai studies. The complete current mappings of each face are preserved across its parts. |
| Region-specific subset CFF OTF | HK Serif follows the fork’s HK subset plus the HK additions. KX subsets include the reviewed Kangxi selections, ASCII and CJK punctuation. The six Kai studies contain their available regional drawings. |
| Per-weight OTC and static Super OTC | Static collections group the available regions and parts by design. The all-weight collection for the nine development faces currently has Regular only. The reviewed KX sets also have true multiweight collections. Static Sans Mono includes full Regular and Bold, per-weight collections and a combined Super OTC. |
| Variable CFF2 OTF and variable TrueType TTF | KX Sans, KX Serif and KX Sans Mono each have full language-specific parts, regional subsets and a collection of full parts for each outline encoding. All fifteen KX selections use glyph IDs from the cloned Noto masters. Other characters retain the underlying regional defaults. |
| Google Fonts distribution form | Regional weight-variable TrueType files named with the weight axis in brackets. These are downloadable font files. The project has not submitted these families to the Google Fonts catalog. |
| Android distribution forms | Proportional KX Sans and Serif ship weight 400–900 variable TrueType collections and WOFF2-encoded collections. Each WOFF2 is decoded and its constituent faces checked. |
| Pixel style | Separate 8, 10 and 12 px designs, each in Regular 400 only. The HK specimen contains 十, 吉 and 𠮷 on each grid. It includes single-face OFF5 outlines, named CFF OTF parts and collections, standalone monochrome BDF, and installable TrueType parts with monochrome EBDT/EBLC strikes and matching outlines. |

The two KX variable Sans products preserve the upstream weight ranges of 100–900 for proportional Sans and 400–700 for Mono. Serif uses 200–900. Reviewed variable regional subsets include the fifteen KX characters, basic ASCII and CJK punctuation available in the master. The same subsets supply the multiweight static proofs. The HK Serif additions and the Kai drawings currently have Regular artwork. Further regional pixel drawings and compatible variable masters remain open. Each pixel grid is an independent design. A size axis or scaled outline cannot supply the other drawings.

## Coverage and fallback

The two original parts contain the BMP and supplementary subsets of the 44,854-character union recorded in `core-ranges.txt`. This file freezes part membership across releases, subsets, outline formats, weights and pixel sizes. New base characters have stable part numbers from 3 upward, one reserved number per 8,192-code-point interval. An absent part in a regional subset is omitted. A variation selector follows its base. The subsetter keeps layout and composite dependencies and checks the final glyph count of every part. If additional layout glyphs would take a part above 65,535, revise the shared allocation before shipping it. A build with an incomplete mapping or an overfull part fails.

For example, in HK Serif choose **CJKFont1 Serif HK Part 1** followed by **CJKFont1 Serif HK Part 2**. Characters 香 and 港 come from Part 1. 𫬷 and 𭉝 come from Part 2. In the HK pixel study, 吉 uses Part 1 and 𠮷 uses Part 2. In all three grids the upper horizontal of 吉 is longer than the lower one, and 𠮷 has the reverse proportions. The hand-drawn grids use the cloned HK Serif outlines as their reference. Each BDF and sfnt strike is selected explicitly with FreeType and compared cell by cell, including the baseline and advance. These three glyphs establish the export and rendering behavior. Regional design review and full pixel coverage are tracked in issue #1.

## Rebuild

The release workflow builds the static parts from the checksummed v0.101 compatibility OTFs and takes the variable masters, regional subset definition and original Mono OTFs from this fork. Run the following commands with the dependencies and WOFF2 tools from the workflow available. Use a separate output directory for each command.

```sh
python work/formats/multipart.py static build/static INPUT_OTF_DIRECTORY
python work/formats/check.py static build/static INPUT_OTF_DIRECTORY
python work/formats/variable.py Sans build/sans
python work/formats/check.py Sans build/sans
python work/formats/variable.py Serif build/serif
python work/formats/check.py Serif build/serif
python work/formats/variable.py SansMono build/mono
python work/formats/check.py SansMono build/mono
python work/formats/bitmap.py build/bitmap
python work/formats/check.py bitmap build/bitmap
```

[Upstream Sans releases](https://github.com/notofonts/noto-cjk/tree/main/Sans) · [Upstream Serif releases](https://github.com/notofonts/noto-cjk/tree/main/Serif) · [Upstream Google Fonts and Android packaging](https://github.com/notofonts/noto-cjk/blob/main/build-gf.sh) · [Project issue and coverage](https://github.com/c933103/cjkfont1/issues/1)
