# Widths in CJKFont1

[Release matrix](release-matrix.md) · [Regular measurements](../widths-0113.tsv) · [Full repertoire](../unicode-targets.md#full-unicode-target)

## Recommendation for review

Keep the normal Sans and Serif families mixed-width. Make proportional kana available in every regional edition. Keep a reliable grid as a separate choice, starting with Sans Mono. These are proposals. They do not change the files in 0.113 or add editions to the matrix.

A P suffix alone does not say which characters change. Compare [MS Gothic](https://learn.microsoft.com/en-us/typography/font-list/ms-gothic) with [MS PGothic](https://learn.microsoft.com/en-us/typography/font-list/ms-pgothic), Taiwan's MingLiU and PMingLiU, and Korea's GulimChe and Gulim. A family can vary Latin advances while keeping its East Asian text on a grid. For CJKFont1, define the affected scripts and punctuation explicitly.

| Text edition | Suggested ordinary spacing | Optional setting to test |
| --- | --- | --- |
| JP and JP-N | Full-em Han and kana. Give punctuation its normal space, adjusting adjacent punctuation and line edges in context. | Proportional kana for running text or headings, with a separate trial of tighter punctuation. Compare JP and JP-N with identical spacing. |
| TC (Taiwan), HK, MO, SC (including SG and MY) | Full-em Han, kana and CJK punctuation. Preserve each region's punctuation placement. | Allow Japanese runs to use proportional kana without narrowing surrounding Chinese punctuation. Test regional punctuation compression separately. |
| KR | Keep fixed Hangul syllable advances in normal text, with Korean punctuation conventions. Preserve the different inputs used in horizontal and vertical text. | Assess proportional Hangul separately. Offer the same kana option for Japanese runs. |
| KX and other historical editions | Base the spacing on the typographic model of the edition. | Review mixed-script runs alongside historical specimens. |
| Strict grid candidate, starting with Sans Mono | One cell for narrow Latin, Greek and Cyrillic letters. Two cells for Han, ordinary kana, Hangul syllables and fullwidth punctuation. | Explicitly test halfwidth kana, wide forms and ambiguous-width characters against the intended editor or terminal. |

- **Japanese.** [JLREQ](https://www.w3.org/TR/jlreq/) describes spacing around punctuation, including combinations of a half-em glyph area and adjoining space. A full-em font advance can implement the ordinary case. Unconditionally halving every stop loses the space in ordinary prose. Compare a single stop, adjacent closing brackets and line breaks. Test ruby, vertical layout and manuscript grids separately.
- **Chinese.** [CLREQ](https://www.w3.org/TR/clreq/) describes adjustments at line edges and adjacent punctuation. Keep placement and advance independent. Test centered and side-positioned marks in their respective faces and both Name and Title Mark defaults.
- **Korean.** [KLREQ §§4.1, 6.1](https://www.w3.org/TR/klreq/?lang=en) describes both fixed and proportional Hangul, with ordinary horizontal comma and period U+002C/U+002E and vertical U+3001/U+3002. Respect explicitly typed fullwidth forms. No automatic change of input characters is implied.

## What the Regular fonts do today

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

## Implementation trials

1. Compare the current default with proportional kana applied only to kana runs. Include small kana, long sound marks, voicing marks, iteration marks and kana following a script change. Test the boundaries of Japanese text inside Chinese and Korean paragraphs. Keep the current full-em vertical default during the horizontal trial.
2. For contextual compression, compare [OpenType chws](https://learn.microsoft.com/en-us/typography/opentype/spec/features_ae#chws) and its vertical counterpart with application-level spacing. Coordinate spacing with the layout engine so the same space is removed only once. Test [palt and pwid](https://learn.microsoft.com/en-us/typography/opentype/spec/features_pt) separately. A preconfigured P family is useful only if the intended applications cannot select the preferred spacing. Test JP and JP-N together before scheduling one.
3. In the strict grid, align clusters to integral cells. Fit wide letters with designed outlines and sidebearings. Preserve accents, combining marks, Hangul jamo composition, IVS, joining and emoji clusters. Check cursor positions and column boundaries with mixed text and both punctuation defaults. Report scripts and applications where the grid fails. Decide on further fixed-width families after testing Sans Mono.

## Reproduce

Use the four original 0.113 preview 2 Regular ZIPs in `regular/` and Python with fontTools and uharfbuzz. The [probe](../../../tools/width_probe.py) verifies selections and archives, then shapes Part 1 samples in isolation with explicit script and language. It also shapes the full modern Hangul syllable range in one run. The TSV gives each feature independently. The last three columns count glyph changes against Russian for бвгджзийклмнптцшщъью. These checks measure advance and glyph selection. They do not evaluate ink placement, paragraph layout, other weights or italic artwork.

```sh
python tools/width_probe.py regular widths-0113.tsv
python tools/test_future_targets.py
```
