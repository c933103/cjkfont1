# CJKFont1 fonts

Download the fork’s single-face 24-bit OFF5 fonts and named multipart compatibility editions from [CJKFont1 Releases](https://github.com/c933103/cjkfont1/releases). The [format guide](work/formats/README.md) lists the static, variable and collection downloads and the glyph coverage of each development build. [CJKFont1 Pixel](work/formats/grids/README.md) is a separate typeface drawn specifically for 8, 10 and 12 px, with native bitmap and outline downloads. [Project tracker](https://github.com/c933103/cjkfont1/issues/1)

See the [coverage report and drawing sources](work/coverage/README.md) for per-face Han counts, historical checks and the remaining gaps in [v0.102](https://github.com/c933103/cjkfont1/releases/tag/v0.102). The [repertoire audit](work/reports/README.md) also measures IICore, radicals, strokes and historical scripts.

The [expanded original regional editions](work/noto-regions/README.md) cover JP, KR, SC, TC and HK across Sans, Serif and Sans Mono. The [v0.103 downloads and per-face coverage](https://github.com/c933103/cjkfont1/releases/tag/v0.103) include the complete static weight sets and variable fonts.

The [component-fit audit](work/qa/README.md) records per-glyph geometry findings in the released regional editions and the checks applied to future builds.

## Download Unicode 0.113 preview 2

Choose a family, weight and punctuation default. Install **both TTCs from the same ZIP** and select Parts 1–4 in order. Sans Regular and Bold include Sans Mono.

**Unicode 0.113 Sans Regular** — [Conventional](https://github.com/c933103/cjkfont1/releases/download/v0.113-ntm-preview2/CJKFont1-0.113-Sans-Regular-conventional.zip) · [Name and Title Mark](https://github.com/c933103/cjkfont1/releases/download/v0.113-ntm-preview2/CJKFont1-0.113-Sans-Regular-name-title-mark.zip) · [All 28 ZIPs](https://github.com/c933103/cjkfont1/releases/tag/v0.113-ntm-preview2)

Select MO for Macau and HK for Hong Kong. SC serves simplified Chinese in Singapore and Malaysia. HK, MO, TC and SC support both punctuation defaults. A complete name or title needs one shaping run for font-only rendering. A change in weight, slant, size or fallback can split the run. The [optional paragraph layout example](work/marks-v2/README.md#optional-application-experiment) handles changes across runs.

Read the [installation guide](CJKFont1/Unicode/README.md) and [base verification report](work/unicode/README.md). The [release matrix](work/reports/future/release-matrix.md) lists [weights by style](work/reports/future/release-matrix.md#weights-by-style), [file formats](work/reports/future/release-matrix.md#font-file-formats) and [release method](work/reports/future/release-matrix.md#release-method). The earlier [Unicode 0.111 packages](https://github.com/c933103/cjkfont1/releases/tag/v0.111-unicode) remain available. Part membership changed in 0.113. Replace all four parts together.

## Coverage priorities

The [redesigned Sans Mono](work/reports/future/widths.md#strict-sans-mono-release-goal) will replace the current placeholder once its drawings and 1:2 grid pass review. New Unicode builds [add 40 units on each side of a Hangul block](work/reports/future/widths.md#hangul-in-sans-mono) in Sans Mono Regular and Bold. Existing previews remain available. Ordinary Sans and Serif follow [regional defaults for horizontal and vertical text](work/reports/future/regional-spacing.md#ordinary-text-defaults). The [Korean font comparison](work/reports/future/korean-mono.md) explains the different Hangul advances in prose and code.

Each static Sans, Sans Mono and Serif edition covers the project's 102,999 Unicode 18 Han scalars, including all 42,720 in Extension B. Tests include HKSCS, MSCS, IICore, the Noto CJK union, 29,642 registered IVS and 1,063 standardized pairs in Unicode 0.113. Regional drawing review and Kangxi verification remain open.

The [full Unicode target](work/reports/unicode-targets.md#full-unicode-target) covers all 172,808 Unicode 18 characters, all variation and presentation sequences, every registered IVS and all regional and historical forms. Track Unicode 19 draft additions separately. The [0.113 Regular audit](work/reports/full-unicode-0113-gaps.tsv) lists 54,647 missing text characters by block. It separates the target from the [original Regular measurements](work/reports/target-regular.tsv). The [legacy text assessment](work/reports/legacy-text.md) covers conversion, conflicting private assignments and [regional compatibility editions](work/reports/legacy-text.md#regional-release-targets).

**Unicode takes priority in every edition.** A private profile can add mappings to a regional base. Selecting one must preserve the base's standard characters, regional forms and variation sequences. Handle [historical reassignments](work/reports/legacy-text.md#cns-and-unicode) during explicit import.

The [future coverage plan](work/reports/future/README.md) tracks 49,815 distinct drawing records for review, additional source IDs, and progressively wider Japanese family-register coverage. It sets capacity goals separately from verified glyph coverage. For [overlapping private codes](work/reports/legacy-text.md#overlapping-private-values), select the source and edition explicitly. Automatic marker substitution can silently change the displayed character.

## Glyph sources

Edit [drawings and master references](work/glyphs/README.md) independently of [mapping candidates](work/mappings/README.md) and [release profiles](work/reports/future/release-profiles.tsv). Stable form IDs let a drawing exist before it has an encoding and let several sources reuse one drawing. An inventory link alone does not establish glyph coverage.

## PUA and IVS support

The [private-use area (PUA) and ideographic variation sequence (IVS) guide](work/PUA-and-IVS.md) reports variation sequence counts by regional face, explains how to check a specific variant and gives the experimental character assignments.

- **Japanese releases.** Plan [JP for JIS90 and JP-N for JIS2004](work/reports/future/release-matrix.md#japanese-defaults) as separately selectable faces with the same Unicode coverage. Preview 2 has a single JP selection.
- **Macau (MO) release.** Provide a separate MO face alongside HK for each applicable style, with both conventional and `Name and Title Mark` defaults. HKSCS-2016 and MSCS-2020 show distinct defaults for plain 𣟂 (U+237C2) and 蔴 (U+8534). See the [chart comparisons and release checks](work/reports/future/release-matrix.md#macau-and-hong-kong).
- **Singapore and Malaysia.** Use the SC editions for simplified Chinese in both regions. The [Unicode source comparison and printed examples](work/reports/future/release-matrix.md#singapore-and-malaysia) explain the decision. Keep regional character coverage in scope.
- **Planned releases.** Target five selectable [compatibility editions](work/reports/legacy-text.md#regional-release-targets) per applicable style. JP-GJ uses JP, TW-CNS uses TC and SC-GB uses SC. CBETA and [EACC](work/reports/legacy-text.md#eacc) each provisionally use Taiwan (TC) with independent private mappings and both punctuation defaults. See the [style × edition plan](work/reports/future/release-matrix.md). The [main release](work/reports/legacy-text.md#main-release) includes validated punctuation marks.
- **Regional and library characters.** The [source repertoire targets](work/reports/regional-ideographs.md) cover unencoded characters and distinct forms that share a Unicode mapping. They include CCCII, EACC, the Hong Kong HKIUG table, regional standards and Buddhist text collections. Core Big5 Han and HKSCS already have Unicode representations. MSCS also uses registered variation sequences. The [round-trip tests](work/reports/roundtrips.md) show where normalization, shared encodings and identical glyphs can lose distinctions.
- **TRON Code and historical collections.** The [Unicode and TRON comparison](work/reports/unicode-and-tron.md) tracks GT書体, 大漢和辞典 and related sources by edition and position. The font cannot recover a source ID lost during conversion.
- **Japanese administrative text.** The [coverage target](work/reports/japanese-admin.md) is the full 行政事務標準文字 (MJ+) repertoire, including 文字情報基盤 (MJ), 変体仮名, GJ additions and non-kanji. Older documents also require independent 住基ネット明朝互換 and 戸籍統一文字 support. Coverage is incomplete, including IVS and private-use mappings.
- **Chinese name and title marks.** Use the adopted [eleven private variation sequences](work/PUA-and-IVS.md#chinese-name-and-title-marks--adopted-variation-sequence-design) for 專名號 and 書名號甲式／乙式 in both writing directions. Only HK, MO (Macau), TC (Taiwan) and SC (mainland China) editions receive feature support and both named variants: ordinary unsuffixed family (conventional default) and `Name and Title Mark` (new default), with identical explicit VS overrides. Other regional editions omit the feature. This is mandatory for every current and future eligible style, weight, axis, pixel size, historical variant, compatibility edition and layout-capable release format, not merely the Sans/Serif preview; see the [release policy](work/reports/future/name-title-mark-release-policy.json). Prefer unlimited spans within one run; if a cap is necessary support 8,192 characters. See the [Marks v2 implementation and preview limits](work/marks-v2/README.md). The eight Marks v1 PUA assignments U+103D68–U+103D6F are retired, not reserved for future releases.

## Upstream Noto CJK fonts

Download individual fonts from the download guides for [Noto Sans CJK](https://github.com/googlefonts/noto-cjk/tree/main/Sans#downloading-noto-sans-cjk) or [Noto Serif CJK](https://github.com/googlefonts/noto-cjk/tree/main/Serif#downloading-noto-serif-cjk) or look in [Releases](https://github.com/googlefonts/noto-cjk/releases)

Release notes and version history are documented separately for [Sans](https://github.com/googlefonts/noto-cjk/blob/main/Sans/NEWS.md#noto-sans-cjk-release-notes) and [Serif](https://github.com/googlefonts/noto-cjk/blob/main/Serif/NEWS.md#noto-serif-cjk-release-notes)

Noto CJK fonts are also available on [Google Fonts](https://fonts.google.com/noto/fonts) but under different names than in this repository. The two letter code here is replaced at Google Fonts as follows:

- *JP* -> *Japanese*
- *KR* -> *Korean*
- *SC* -> *Simplified Chinese*
- *TC* -> *Traditional Chinese*
- *HK* -> *Hong Kong*
