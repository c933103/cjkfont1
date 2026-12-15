# Unicode, IVS and regional coverage target

For the current static implementation see the [Unicode base preview](../unicode/README.md) and its [exported collection measurements](../unicode/coverage.tsv). The original comparison below remains fixed.

**First priority** is the union of the Unicode 18 repertoire below, relevant Unicode 19 draft additions, all registered ideographic variation sequences (IVS) and all regional forms. Include the Unicode portions of administrative, library, historical and vendor sets here, regardless of the original encoding. **Second priority** is preserving remaining source distinctions and reading private or legacy text through [versioned compatibility profiles](legacy-text.md). Existing compatibility commitments remain in force.

**The regional Unicode base controls standard text in every edition.** Compare nominal glyphs, SVS, registered IVS and regional shaping against the same base, style, weight, language and direction with the private profile absent. Compare rendered forms and metrics since glyph IDs can differ between builds. A legacy table cannot supply a different default at a standard code point, even if the base glyph is still missing. Count such gaps as Unicode work. See the [CNS reassignment checks](legacy-text.md#cns-and-unicode).

These counts are targets. Released builds retain their own measurements. The draft is provisional and cannot change a stable mapping silently.

| Unit | Unicode 18 | Unicode 19 development snapshot | Original Regular union against 18 |
| --- | ---: | ---: | ---: |
| Selected text scalars | 143,448 | 143,959 | 44,835 |
| Of which unified and compatibility Han | 102,999 | 103,494 | 30,315 |
| Layout characters and selectors, separate | 288 | 288 | Test in context |
| Standardized variation pairs on selected bases | 1,063 | 1,065 | 381 |
| Text and emoji presentation pairs on selected bases | 448 | 448 | 0 explicit |
| IRG source references | 269,617 | 280,524 | Requires glyph review |

The independent [IVD dated 2026-08-03](https://www.unicode.org/ivd/data/2026-08-03/) adds **29,642 distinct pairs** on 15,304 bases. The original Regular union explicitly maps 14,718. Another 14,924 lack an explicit mapping in that union. See the [per-face breakdown](target-regular.tsv) for the original Sans, Sans Mono and Serif collections. A format 14 entry selecting the default glyph counts as mapped. Dropping a selector does not. These figures measure cmap entries and say nothing about outline accuracy.

The [future targets and review files](future/README.md) specify the following stages, including source-specific variants, grouped family-register forms and archival recovery. Keep their review counts separate from the Unicode inventory. Move verified standard mappings into the first stage as they become available.

## What is included

The [stable inventory](targets-18.0.0.tsv) and [draft inventory](targets-dev.tsv) give inclusive hexadecimal ranges. Read the `text` and `layout` rows separately. Other rows describe overlapping reasons for inclusion. The earlier 44,836 original mappings include U+00AD SOFT HYPHEN, counted under layout here.

- Include every assigned unified and compatibility Han ideograph, including the supplementary planes and both draft component blocks. Exclude reserved holes, surrogates, noncharacters and private allocations from the standard target.
- Include Han and related script properties and extensions, ideographic properties, radicals, strokes, IDS operators, iteration and numeral signs, punctuation, enclosed characters, squared units, Mahjong tiles, width and vertical forms. Include kana, Hangul, Bopomofo, Yi, Tangut and components, Khitan Small Script, Nüshu, Jurchen and Seal. Keep encoded historical scripts separate from rendering ordinary Han in a historical style.
- For mixed text, include Latin, Greek, Cyrillic, phonetics, combining marks, the original Regular repertoire, plus assigned East Asian wide, fullwidth, halfwidth and ambiguous characters. This broad width rule includes pictographs and symbols. A companion face may supply them. Retain every upstream face's individual mappings and layout behavior. Test interlinear annotation controls and selectors in context.
- Include the additional characters found by comparing JIS, CCCII and CBETA mappings against these rules. Continue checking each source for omissions. [The selection rules](../../tools/unicode_targets.py) define this snapshot. No closed list of blocks establishes that all characters bearing ideographs have been discovered.

### Draft changes

The [511 additional text scalars](target-changes.tsv) comprise 495 Han, two ideographic punctuation characters and 14 Latin, Greek, Cyrillic or combining characters. The 495 include [U+2B81F in Extension D](https://www.unicode.org/L2/L2026/26232.htm#189-C7) and [494 components](https://www.unicode.org/L2/L2026/26151.htm#188-C43) at U+2FA20–2FA96 and U+2FAA0–2FC16. Test U+16FE5 and U+16FE6 vertically and horizontally, including U+16FE6 FE00 corner-justified and U+16FE6 FE01 centered.

Keep draft mappings in a separately identified preview. Refresh from the [Unicode review releases](https://www.unicode.org/versions/beta.html) at alpha, beta and final. Diff changed source IDs, charts and variation sequences even where the base scalar remains unchanged. Review every removal and reassignment before migrating. The [numbered release comparison](../qa/README.md#annual-unicode-changes) remains separate. Refresh the IVD whenever a new registration is published.

## Sequence and regional acceptance

The [IVS inventory](ivd-targets.tsv) groups inclusive base ranges by collection and selector. Combine all rows with the same key. Preserve 39,509 registrations, including 9,867 pairs shared by two collections. Retain historical input support for deprecated registrations and follow [registrar recommendations](https://www.unicode.org/ivd/pri/pri546/) for new input.

| Collection | Registered pairs | Original Regular union |
| --- | ---: | ---: |
| Adobe-Japan1 | 14,684 | 14,682 |
| Hanyo-Denshi | 13,045 | 0 |
| Moji_Joho | 11,392 | 0 |
| CAAPH | 198 | 0 |
| MSARG | 154 | 0 |
| KRName | 36 | 36 |

For every [IRG source position](regional-targets-by-source.tsv), retain its source property, source identifier, scalar and edition. Include G, H, J, K, KP, M, S, SG, T, UK, U and V where present. The draft adds SG as a separate property. S and SG have different meanings. The [source counts](reference-counts.tsv) include 1,047 added T records, of which 700 reference already encoded characters and 347 use the TCP prefix for new components. A source identifier can change on an existing character. Use the expanded records for individual additions and removals.

Treat every regional distinction as in scope, including forms beyond the IRG columns, unregistered local variants and historical standards. Review additional HK glyph, MJ, Kangxi, Japanese old/new form, simplified, traditional, compatibility and Z-variant evidence as well as the historical script sources. A relation between characters does not authorize substituting one for the other. Source references can share a drawing after comparison with exemplars. Some reference drawings change without the ID changing. For example, [UTC 189](https://www.unicode.org/L2/L2026/26232.htm) requires checking G U+2AE99, U+2B622 and U+2CCA3, T U+3097C and U U+2BAD5.

1. For each style and applicable region, test the default, language selection and explicit sequence in horizontal and vertical text. Preserve JP, KR, SC, TC, HK and KX defaults. Expose further distinctions through registered sequences, supported language selection, historical features or named companion faces. A regional default cannot override an explicit IVS. Keep every applicable JIS edition and Japanese administrative form in the [project tracker](https://github.com/c933103/cjkfont1/issues/1) in scope.
2. Record expected source and edition, face, size, direction, language, feature settings, selected glyph and visual proof against the exemplar. Check shaping with fallback disabled and in the shipping configuration. Where selectors are ignored, characters disappear, outlines collapse distinctions or evidence is missing, leave the cell open. Preserve base and selector together across multipart fonts.
3. Report mapping, selection and reviewed drawing separately for each face, including the independent pixel sizes and applicable historical designs. Leave unsupported distinctions visible. The IRG counts measure references, not distinct drawings or a complete catalogue of local forms.

## Reproduce the inventories

Use Python 3.12 with fontTools and the two original Regular TTCs in this repository. Run from the repository root.

```sh
python tools/unicode_targets.py output
python tools/legacy_candidates.py output
python tools/test_unicode_targets.py output
```

The first two commands accept `--offline` with a populated cache and `--cache DIRECTORY` to share one. The [lock file](../../tools/unicode_targets.json) pins [Unicode data](https://github.com/unicode-org/unicodetools/tree/dab2709cbea876ec702b6cb150921e8e611e4891/unicodetools/data/ucd) as of 4 December 2026 and the independent IVD file by SHA-256. On refresh inventory every new source file, update the pins and review the generated differences before replacing the snapshots. The tests compare the compact tables, complete IRG base coverage, exact registered pairs, JIS codec output and private collisions.

The expanded `references.tsv` retains property, scalar, original ID and edition status. The compact regional file lists affected scalars by property and change type, so a replacement can appear under both added and removed. The expanded `sequences.tsv` retains collection IDs or standardized descriptions. Keep both when reviewing variants. Unicode data © Unicode, Inc. See the [Unicode license](UNICODE-LICENSE.txt).
