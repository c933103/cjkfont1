# CJKFont1 Unicode 0.113 development build

This build adds the remaining **1,359 registered IVS** and **45 standardized sequences** to 0.112. Every registered IVS and every standardized pair in the earlier selection now has a mapping. See the [full Unicode audit](../reports/unicode-targets.md#gap-from-unicode-0113-preview-2) for remaining work. Design review is still in progress. The nominal repertoire is unchanged. The [previous 0.111 release](../../CJKFont1/Unicode/0.111/) remains available. See the [build workflow](../../.github/workflows/unicode-base.yml) and [publication procedure](../../CJKFont1/Unicode/README.md#publishing-a-verified-preview).

**Install both collections for one family and weight. Use four matching names in order.** For example, install `CJKFont1UnicodeSans-Regular.ttc` and `CJKFont1HanSans-Regular.ttc` and list `CJKFont1 Unicode Sans HK Part 1` through `CJKFont1 Unicode Sans HK Part 4`. Single-family applications can pick unrelated fallback fonts. See [installation](INSTALL.txt) and [per-weight measurements and SHA-256 digests](coverage.tsv).

## Sans Mono Hangul after 0.113 preview 2

New Regular and Bold builds give Hangul a 1,000-unit advance in every Sans Mono edition. The [release rule](../reports/future/widths.md#hangul-in-sans-mono) keeps the drawings, adds 40 units on each side of the block and changes no spacing in ordinary Sans. Existing documents can reflow. The [coverage table](coverage.tsv) pins the earlier preview inputs. New builds produce their own hashes.

[The builder](mono_hangul.py) adjusts the initial move and stem hints of the Hangul CFF glyphs and preserves vertical placement. Part 1 shares the revised outlines among the seven Mono regions. It adds 52 glyph slots for halfwidth aliases to preserve their old metrics independently of ordinary jamo. Parts 2–4 keep their previous tables. Install all four matching parts.

The main verifier runs [the Mono checks](verify_mono.py) automatically. To repeat them after generating both punctuation editions, pass the Unicode TTCs for Sans Regular and Bold to `python work/unicode/verify_mono.py`. The checks compare drawing commands, horizontal and vertical metrics, shaped syllables in NFC and NFD, historical clusters, tone marks, word spacing and mixed Korean runs. For an isolated comparison with an archived collection, run the following in a separate output directory.

```sh
python work/unicode/mono_hangul.py original/CJKFont1UnicodeSans-Regular.ttc padded.ttc
python work/unicode/verify_mono.py padded.ttc
```

To regenerate the [column proof](../reports/future/mono-hangul.svg), place the conventional 0.113 preview 2 Sans Regular Unicode TTC in `original` and the newly built Regular and Bold Unicode TTCs in `out`. Run `python work/unicode/mono_proof.py original out work/reports/future/mono-hangul.svg`.

## Measured repertoire

The 14 weight builds produce 112 editions across JP, KR, SC, TC, HK, KX and MO. Sans and Serif each have seven weights. Sans Regular and Bold also include Sans Mono. Each edition maps **117,729 of 143,448 earlier target text scalars** plus U+00AD as a layout control. All 102,999 Han scalars in the [Unicode 18 target](../reports/unicode-targets.md) remain covered. The earlier selection lacks 25,719 text mappings. The expanded target raises that gap to 54,647 in Regular. Draft characters, private profiles and native bitmap designs remain separate.

| Inventory | Passed in each edition | How coverage is checked |
| --- | ---: | --- |
| HKSCS with current amendments | 5,037 / 5,037 | 5,033 scalars and four decomposed inputs |
| Unihan Hong Kong sources | 17,669 / 17,669 | All nominal characters |
| MSCS 2022 | 443 / 443 | 348 Han bases, 16 other scalars, 79 additional variants |
| IICore | 9,810 / 9,810 | All in Part 1 |
| Extension B | 42,720 / 42,720 | U+20000 through U+2A6DF |
| Original Noto CJK union | 44,836 / 44,836 | All original nominal characters, including soft hyphen |
| Kangxi Radicals | 214 / 214 | Nominal range U+2F00 through U+2FD5 |

These inventories overlap. The [mapping evidence](../mappings/unicode/README.md) gives their sources. The Noto comparison covers the CJK repository. Other Noto script families have separate inventories.

| Named part | Sans and Sans Mono | Serif | Contents |
| --- | ---: | ---: | --- |
| 1 | 25,255 | 25,232 | Non-Han text, IICore, MSCS, original standardized bases and historical selections |
| 2 | 19,915 | 19,881 | Further original Han |
| 3 | 40,583 | 40,634 | Remaining Extension B |
| 4 | 31,977 | 31,983 | Remaining Han including compatibility characters |

The four parts have disjoint nominal mappings. Each selector stays with its base. The assignment of bases to parts is unchanged from 0.112. Part 2 has 5,601 bases that were in Part 1 in 0.111. Update all four parts together. The largest face has 62,112 glyphs, leaving 3,423 slots under the 65,535 limit. Parts 1 and 2 share CFF data within each part. Parts 3 and 4 use shared TrueType outlines and language substitutions. Separate collections keep the two outline formats apart for compatibility. Prior growth supplements and the Fit, Neighbour and Join studies remain independent.

![Compiled Hong Kong, Macao and Extension B forms](details.png)

## Drawing status

- The [Hong Kong compositions and phonetics](../glyphs/extended/README.md) supply 𫬷, 𭉝 and nine missing phonetic letters. The earlier [symbol and Extension A specimen](proof.png) is also rendered from this version.
- Select MO for Macao defaults. The 427 Han reference forms come from the government's Hei_MSCS master. All editions support the 154 MSARG selector pairs and the four relevant compatibility sequences. The same Hei reference design is used in Serif and across weights pending style-specific drawing. The original U+675E FE00 form remains available in the original defaults.
- The additional [stroke-based drawings](../glyphs/extended/README.md) use per-weight Gothic and Mincho outlines. Named regional candidates require a matching IRG source. Many positions still share one drawing. A regional link identifies a candidate and does not certify that every component matches the regional standard. These drawings are unhinted.
- JP, KR, SC, TC and HK keep their original nominal forms. MO and KX start with HK. KX locks 31 dictionary-backed entries from the [original selections](../regular/regional.json) and [witness table](../coverage/kx-witnesses.tsv). That historical check is independent of covering the Kangxi Radicals block.

## Variation coverage

The [2026-08-03 IVD](https://www.unicode.org/ivd/data/2026-08-03/) contains 29,642 distinct pairs. All are encoded in each edition. The Unicode 18 standardized sequences are counted separately. The table below uses the earlier CJK scope. The [full selector audit](../reports/full-unicode-0113-pairs.tsv) includes all scripts and both emoji presentation selectors.

| Inventory | 0.111 | 0.112 | Added | 0.113 | Missing |
| --- | ---: | ---: | ---: | ---: | ---: |
| Adobe-Japan1 | 14,684 | 14,684 | 0 | 14,684 | 0 |
| Moji_Joho | 2,526 | 10,206 | 1,186 | 11,392 | 0 |
| Hanyo-Denshi | 2,466 | 11,757 | 1,288 | 13,045 | 0 |
| KRName | 36 | 36 | 0 | 36 | 0 |
| CAAPH | 0 | 198 | 0 | 198 | 0 |
| MSARG | 154 | 154 | 0 | 154 | 0 |
| **Distinct IVS** | **17,400** | **28,283** | **1,359** | **29,642** | **0** |
| Standardized sequences | 428 | 1,018 | 45 | 1,063 | 0 |

The Japanese collections share 9,867 pairs. The [1,359 new IVS](../mappings/unicode/review.tsv) comprise 1,115 shared pairs, 71 exclusive to Moji_Joho and 173 exclusive to Hanyo-Denshi. The [45 new standardized pairs](../mappings/unicode/symbols.tsv) cover 17 CJK strokes, 14 math variants, 12 quote forms and two slashed digits. The earlier 1,002 compatibility forms and 16 punctuation variants are preserved.

**Design fidelity** is a separate question. The [chart review](../mappings/unicode/README.md#chart-review-in-0113) checks all 2,435 provisional JIS links against the actual IVD images. Five were corrected, four were visually retained, 1,010 had supporting image and source evidence and 1,416 remain provisional. An additional 546 new mappings have close or conflicting image scores. Four shared MJ and HD pairs favor the MJ design where the charts differ. Four bases have two identical MJ chart drawings and keep separate selector addresses. For individual records see the [original donors](../mappings/unicode/jis-chart.tsv) and [exported Regular measurements](../mappings/unicode/regular-chart.tsv).

To browse a local specimen, run `python work/unicode/review_page.py out review.html` with both families of Regular collections in `out`. The page shows the actual exported glyphs and links to the corresponding chart pages. It includes all 3,839 pairs examined in this round.

![Regular Sans and Serif selector examples in section 04](proof.png)

## Shapes and regional selection

- The new [Sans sources](../glyphs/parametric/sans.tsv) complete U+4DB6–4DBF and U+9FF0–9FFF using selected unmerged Noto strokes. Each target has a shared representative drawing across the defaults, as in the original Serif repertoire. The [IRG references](../mappings/unicode/sans.tsv) identify comparison material. Each listed reference does not have an independently localized form.
- For [U+31350](https://www.unicode.org/charts/PDF/U31350.pdf#page=2), SC and Simplified Chinese language selection use the hooked GHC-0708280 drawing. The other defaults use the straight UTC-03123 reference. U+31350 E0100 always selects the latter. The second added Adobe-Japan1 entry is the annotation form U+6CE8 E0102. See the [drawing notes](../glyphs/parametric/README.md).
- The protected entries give explicit selectors their own glyph addresses. A localized default cannot subsequently replace a selected form. The original vertical punctuation substitutions are preserved. The three new quote choices have separate vertical behavior. Ordinary text keeps the source language substitutions.

## Build and verify

Use Python 3.12 and Node 24 from the checkout root. The Sans build needs the JP, SC, TC and HK Noto Sans variable TrueType files and the requested OTC. Serif needs its requested OTC. All other build inputs are tracked in this repository. Install the pinned dependencies and run with assertions enabled.

```sh
python -m pip install -r work/unicode/requirements.txt
npm ci --prefix work/glyphs/extended --ignore-scripts --no-fund --no-audit
python work/unicode/sources.py
python work/unicode/build.py Sans Regular out
python work/unicode/build.py Serif Regular out
python work/unicode/verify.py out/coverage.tsv out/*.ttc
python work/unicode/proof.py out out/proof.png
python work/unicode/details.py out out/details.png
```

The optional proof uses DejaVu Sans, Bold and Mono for labels. To build every weight, use the workflow or the following loop in Bash before verifying the collections.

```sh
for path in {Sans,Serif}/OTC/*.ttc; do
    weight=${path##*-}
    python work/unicode/build.py "${path%%/*}" "${weight%.ttc}" out
done
```

The [verification program](verify.py) reopens both TTCs per build and runs OpenType Sanitizer. It compares preserved outlines, metrics, vertical origins, original Han shaping and mixed-script runs. It shapes all 30,705 explicit pairs horizontally and vertically under ja, ko, zh-Hans, zh-Hant, zh-HK and und. This exercises 41,267,520 sequence cases. Language substitutions in the added parts are checked against each expected regional address.

FreeType renders all 1,447,817 supplementary glyph slots across the 14 weight builds at 48 ppem to check for blank output. This counts shared glyphs once per part and weight. The MO comparison measures the Dice coefficient of exported and reference ink masks at 192 ppem with up to two pixels of translation after trimming. The lowest score was 0.97223. This measures fidelity to the reference. It cannot establish historical authenticity, stylistic consistency or small-screen legibility.

The verifier regenerates each newly mapped drawing and checks its serialized CFF charstring or TrueType data along with its advances and origin. For a direct regression test, check out the four 0.111 Regular TTCs and run `python work/unicode/compare_preview.py out`. This compares all nominal and unchanged selector outlines and metrics in 21 Regular editions across both families, isolates the five corrections and checks for identical sibling outlines. To compare directly with 0.112, pass `--release112 old` with those four TTCs together in `old`. It compares exact drawing commands, so small visual differences and mistaken source identifications still require review.

Font and data credits appear in the [notices](../mappings/unicode/NOTICE.txt), [Unicode license](../reports/UNICODE-LICENSE.txt), [additional source directory](../glyphs/extended/) and the [Sans](../../Sans/LICENSE) and [Serif](../../Serif/LICENSE) licenses.
