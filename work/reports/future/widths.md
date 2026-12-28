# Widths in CJKFont1

[Release matrix](release-matrix.md) · [Regular measurements](../widths-0113.tsv) · [Full repertoire](../unicode-targets.md#full-unicode-target)

## Strict Sans Mono release goal

**Adopted for a future release.** Replace the inherited placeholder with a single redesigned 1:2 Sans Mono. Reuse its planned selections. Preserve earlier releases as archives and document line reflow when users upgrade. Adapt existing glyphs, adjust their outlines and spacing, and create new monospace drawings wherever a character needs one. A character already present in the cmap can need a completely new drawing. The [matrix](release-matrix.md#width-choices) covers Regular 400, Bold 700, the 400–700 axis, all applicable regions, profiles and punctuation defaults. Keep the 0.113 files unchanged.

Start from the CJK family's designs. The original [Noto CJK](https://github.com/notofonts/noto-cjk/tree/Sans2.004/Sans) Mono selection changes which glyphs 95 printable ASCII codes (including space) and six other codes select. Its default Greek, Cyrillic and Hangul advances still match the ordinary Sans design. In the 0.113 Regular and Bold comparison, all 44,810 inherited nominal advances per selection matched the corresponding source. MO and KX used HK as the metric reference. This comparison covers advances only.

Treat standalone Noto Sans Mono as a separate design reference. Review the [existing 500-unit adaptations](../../glyphs/extended/reference.py) for ŋ ɐ ɔ ɛ ɪ ɵ ʃ ʊ ˆ alongside the inherited alphabet. Compare weight, counters, terminal shape, accent fit, baseline and sidebearings against neighbours. Record the source, license and any edits for each borrowed form.

| Horizontal grid target at 1,000 units/em | Allocation |
| --- | --- |
| Ordinary narrow letters including Latin, Greek and Cyrillic, ASCII punctuation, U+0020, halfwidth kana | One 500-unit cell per spacing character under the narrow policy |
| Han including Hanja, ordinary fullwidth kana, Hangul syllable blocks, U+3000 and fullwidth CJK punctuation | Two cells, 1,000 units each block |
| Attached marks, selectors and joining controls | No independent cell. Preserve positioning and the total of the shaped cluster. |
| Ambiguous characters, emoji, ligatures and complex scripts | Specify the application width policy and test complete runs. Include wide ambiguous settings, explicit wide/halfwidth forms, emoji presentation and joined sequences. |

The [comparison of Korean monospace fonts](korean-mono.md) supports two cells for each Hangul block and one for U+0020. Use the existing outlines with the [padding below](#hangul-in-sans-mono).

For vertical text, keep full-em upright CJK steps and use the [regional forms](regional-spacing.md#ordinary-text-defaults) for each direction. Apply the horizontal grid within sideways runs. Disable prose compression in both directions. Check caret positions and native vertical metrics independently.

### Hangul in Sans Mono

**Add 40 units to each side of each 920-unit Hangul block.** This is the default for all Sans Mono editions. Keep the original strokes and a 500-unit word space. Five syllables and one space in `대학 도서관` take 5,500 units, the same as `大學 圖書館`. A line containing 20 Hangul blocks grows by 1,600 units on upgrade. Ordinary horizontal Sans and Serif retain their respective 920 and 966 advances.

![The 500-unit grid aligns Hangul with Hanja in Regular and Bold](mono-hangul.svg)

The [static Unicode build](../../unicode/mono_hangul.py) applies the change to Regular and Bold. All 11,172 modern syllables use this rule. It also covers standalone and conjoining jamo, historical precompositions and blocks assembled from multiple glyphs. The leading glyph takes the full advance. Following components keep zero advance and move 40 units left relative to the new pen position. Vertical positioning compensates for the origin change, keeping the original artwork in place and the step at 1,000. Preserve inherited tone-mark handling and the 52 halfwidth jamo mappings separately. Their current 920-unit width still needs a dedicated narrow design.

| Exported Sans Mono | Gap between adjacent syllables | Gap with one U+0020 |
| --- | ---: | ---: |
| Regular | 127–340 | 627–840 |
| Bold | 98–320 | 598–820 |

These ranges come from the horizontal ink bounds of all modern syllables in each weight. Adding the smallest right and left margins gives the minimum across all ordered pairs, and the two largest give the maximum. The two ranges remain separate even for the widest unspaced pair and the tightest spaced pair. They measure geometry. Reading comfort still needs review at actual text sizes.

**Redraw only when necessary.** Retain the padded form unless a reproducible problem such as clipping, a collision or a misleading gap remains. Record the input, weight, direction, size and renderer, then compare before and after and retest any shared components. No drawing exceptions in this build. FreeType rendered all 11,172 modern syllables in both weights at 12, 16, 24, 32 and 48 pixels per em without empty glyphs or horizontal overflow. Apply the same policy to future JP-N, private profiles and the 400–700 variable family.

### Release checks

1. **Inventory and draw.** Classify inherited and new forms as reusable, needing adjustment, or needing new artwork. Keep stable [form IDs](../../glyphs/README.md), editable masters, provenance and separate mapping records. Check wide letters such as W, Ω and Ж and narrow letters such as i and ι together. Fit strokes, counters, bearings and anchors optically. Simply changing the advance or scaling the outline horizontally does not establish a finished design.
2. **Check Hangul.** Run the [export verifier](../../unicode/verify_mono.py) on the generated collections. Check decomposed and precomposed text, historical composition, tone marks, isolated jamo, halfwidth forms, vertical origins and typed word spaces. Compare optical fit against Hanja and across syllable structures. See the [920-unit evidence](regional-spacing.md#hangul-and-word-spaces).
3. **Shape and measure.** Retain the [full repertoire and variant targets](../unicode-targets.md). Exercise Greek accents, localized Cyrillic, kana voicing, joining, IVS, emoji and the eleven explicit project pairs where applicable. Prevent default kerning, tracking, contextual compression and proportional features from breaking the grid. A selector can move punctuation ink within the same two cells. Verify horizontal column boundaries separately from vertical metrics.
4. **Validate the exported fonts.** Compare every selection against the declared width policy, including axis intermediates, part boundaries and fallback. Check clipping, mark collisions, column totals, caret movement and wrapping in editors and terminals. Test ambiguous-width policies explicitly. Record failures per application and script. Publish coverage, artwork review and grid results separately.

## Ordinary text defaults

Use the [regional table](regional-spacing.md#ordinary-text-defaults) for ordinary horizontal and vertical text. Keep the grid exclusive to Mono. Test the kana option separately from punctuation and retain the same spacing policy for JP and JP-N. Check historical faces against their own sources.

A P suffix alone does not say which characters change. Compare [MS Gothic](https://learn.microsoft.com/en-us/typography/font-list/ms-gothic) with [MS PGothic](https://learn.microsoft.com/en-us/typography/font-list/ms-pgothic), Taiwan's MingLiU and PMingLiU, and Korea's GulimChe and Gulim. A family can vary Latin advances while keeping its East Asian text on a grid. For CJKFont1, define the affected scripts and punctuation explicitly.

## Regular measurements in 0.113 preview 2

These horizontal advances are in units per 1,000-unit em. The samples below agree across the eleven regional and punctuation selections of each family. The Hangul row covers the entire U+AC00–U+D7A3 range. Other rows are samples.

| Characters | Sans | Serif | Sans Mono |
| --- | ---: | ---: | ---: |
| Latin i W | 275 / 878 | 332 / 1,053 | 500 / 500 |
| Greek ι Ω | 292 / 758 | 303 / 770 | 292 / 758 |
| Cyrillic г Ж | 459 / 898 | 485 / 1,017 | 459 / 898 |
| Han 漢 字 | 1,000 each | 1,000 each | 1,000 each |
| Kana あ い っ カ ト ィ | 1,000 each | 1,000 each | 1,000 each |
| Kana あ い っ with `palt` | 971 / 944 / 797 | 927 / 998 / 766 | 1,000 each |
| CJK 、 。 ， 「 」 （ ） ！ ？ | 1,000 each | 1,000 each | 1,000 each |
| Hangul, 11,172 modern syllables | 920 each | 966 each | 920 each |

The existing `palt` setting narrows both kana and punctuation. In Sans JP it takes 、 and 。 from 1,000 to 500, while ？ becomes 717. The tested `pwid` setting leaves the six kana unchanged. The same sample in Sans Mono stays fixed with `palt`. Selecting the edition's language instead of the sample language did not fix the Greek, Cyrillic or Hangul grid. Switching from Russian to Bulgarian, Serbian or Macedonian produced no glyph ID changes for the 20 sampled Cyrillic letters in any Regular selection. Review [localized forms](../unicode-targets.md#language-and-glyph-variants) separately in each style.

The table gives isolated advances. In a shaped run, pair kerning already shortens the six-kana Serif sample to 5,960 units. See the [Regular and Bold run totals](../spacing-runs-0113.tsv) before using isolated values to predict line length.

## Implementation checks for text

1. Compare the current default with proportional kana applied only to kana runs. Include small kana, long sound marks, voicing marks, iteration marks and mixed-script boundaries. Keep the current full-em vertical default during the horizontal trial.
2. Compare [OpenType chws](https://learn.microsoft.com/en-us/typography/opentype/spec/features_ae#chws) and its vertical counterpart with application-level spacing. Adjust the same space only once. Test [palt and pwid](https://learn.microsoft.com/en-us/typography/opentype/spec/features_pt) independently. Check ruby, line breaks, vertical text and manuscript grids. Document application support for the kana option. No separate P family is planned.

## Reproduce

Use the four original 0.113 preview 2 Regular ZIPs in `regular/` and Python with fontTools and uharfbuzz. The [probe](../../../tools/width_probe.py) verifies selections and archives, then shapes Part 1 samples in isolation with explicit script and language. It also shapes the full modern Hangul syllable range in one run. The TSV gives each feature independently. The last three columns count glyph changes against Russian for бвгджзийклмнптцшщъью. These checks measure advance and glyph selection. They do not evaluate ink placement, paragraph layout, other weights or italic artwork.

```sh
python tools/width_probe.py regular widths-0113.tsv
python tools/test_future_targets.py
```
