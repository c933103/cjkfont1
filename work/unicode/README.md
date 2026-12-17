# CJKFont1 Unicode 0.112 development build

This build adds **10,883 registered IVS** and **590 standardized sequences** without changing the nominal repertoire. The [previous 0.111 release](../../CJKFont1/Unicode/0.111/) remains available. See the [build workflow](../../.github/workflows/unicode-base.yml) and [publication procedure](../../CJKFont1/Unicode/README.md#publishing-a-verified-preview).

**Install both collections for one family and weight. Use four matching names in order.** For example, install `CJKFont1UnicodeSans-Regular.ttc` and `CJKFont1HanSans-Regular.ttc` and list `CJKFont1 Unicode Sans HK Part 1` through `CJKFont1 Unicode Sans HK Part 4`. Single-family applications can pick unrelated fallback fonts. See [installation](INSTALL.txt) and [per-weight measurements and SHA-256 digests](coverage.tsv).

## Measured repertoire

The 14 weight builds produce 112 editions across JP, KR, SC, TC, HK, KX and MO. Sans and Serif each have seven weights. Sans Regular and Bold also include Sans Mono. Each edition maps **117,729 of 143,448 target text scalars** plus U+00AD as a layout control. All 102,999 Han scalars in the [Unicode 18 target](../reports/unicode-targets.md) remain covered. The remaining 25,719 target scalars are outside the Han group. Draft characters, private profiles and native bitmap designs remain separate.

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

The four parts have disjoint nominal mappings. Each selector stays with its base. Part 2 now owns 5,601 bases that previously lived in Part 1. Update all four parts together. The largest face has 61,914 glyphs, leaving 3,621 slots under the 65,535 limit. Parts 1 and 2 share CFF data within each part. Parts 3 and 4 use shared TrueType outlines and language substitutions. Separate collections keep the two outline formats apart for compatibility. Prior growth supplements and the Fit, Neighbour and Join studies remain independent.

![Compiled Hong Kong, Macao and Extension B forms](details.png)

## Drawing status

- The [Hong Kong compositions and phonetics](../glyphs/extended/README.md) supply 𫬷, 𭉝 and nine missing phonetic letters. The earlier [symbol and Extension A specimen](proof.png) is also rendered from this version.
- Select MO for Macao defaults. The 427 Han reference forms come from the government's Hei_MSCS master. All editions support the 154 MSARG selector pairs and the four relevant compatibility sequences. The same Hei reference design is used in Serif and across weights pending style-specific drawing. The original U+675E FE00 form remains available in the original defaults.
- The additional [stroke-based drawings](../glyphs/extended/README.md) use per-weight Gothic and Mincho outlines. Named regional candidates require a matching IRG source. Many positions still share one drawing. A regional link identifies a candidate and does not certify that every component matches the regional standard. These drawings are unhinted.
- JP, KR, SC, TC and HK keep their original nominal forms. MO and KX start with HK. KX locks 31 dictionary-backed entries from the [original selections](../regular/regional.json) and [witness table](../coverage/kx-witnesses.tsv). That historical check is independent of covering the Kangxi Radicals block.

## Variation coverage

The [2026-08-03 IVD](https://www.unicode.org/ivd/data/2026-08-03/) contains 29,642 distinct pairs. Coverage is **28,283 / 29,642** (95.42%). The counts below are per edition.

| Collection | 0.111 | Added | 0.112 | Registered | Missing |
| --- | ---: | ---: | ---: | ---: | ---: |
| Adobe-Japan1 | 14,684 | 0 | 14,684 | 14,684 | 0 |
| Moji_Joho | 2,526 | 7,680 | 10,206 | 11,392 | 1,186 |
| Hanyo-Denshi | 2,466 | 9,291 | 11,757 | 13,045 | 1,288 |
| KRName | 36 | 0 | 36 | 36 | 0 |
| CAAPH | 0 | 198 | 198 | 198 | 0 |
| MSARG | 154 | 0 | 154 | 154 | 0 |
| **Distinct IVS** | **17,400** | **10,883** | **28,283** | **29,642** | **1,359** |
| Standardized sequences | 428 | 590 | 1,018 | 1,063 | 45 |

Moji_Joho and Hanyo-Denshi share 9,867 pairs. Of these, 2,466 were already covered, 6,286 were added and 1,115 remain. The remaining IVS comprise those 1,115 plus 71 exclusive to Moji_Joho and 173 exclusive to Hanyo-Denshi. The standardized sequences include all 1,002 named compatibility forms and the original 16 punctuation variants. The 45 gaps concern quotes, digits, mathematical symbols and CJK strokes. Emoji presentation is separate.

The [deduplicated IVS inventory](../mappings/unicode/ivs-gaps.tsv) and [standardized inventory](../mappings/unicode/svs-gaps.tsv) keep the complete 0.111 gap lists. Filter out rows with `action=add` for the remaining work. The [evidence notes](../mappings/unicode/README.md#variation-sequences-in-0112) explain conflicting sources, same-collection collisions and the [2,435 provisional JIS links](../mappings/unicode/jis-audit.tsv). The 0.112 mappings use explicitly named GlyphWiki stroke sources and the named compatibility scalars. They do not establish that every drawing matches the registrant’s chart. This build makes no new JIS identity assumptions.

![Regular Sans and Serif selector examples in section 04](proof.png)

## Shapes and regional selection

- The new [Sans sources](../glyphs/parametric/sans.tsv) complete U+4DB6–4DBF and U+9FF0–9FFF using selected unmerged Noto strokes. Each target has a shared representative drawing across the defaults, as in the original Serif repertoire. The [IRG references](../mappings/unicode/sans.tsv) identify comparison material. Each listed reference does not have an independently localized form.
- For [U+31350](https://www.unicode.org/charts/PDF/U31350.pdf#page=2), SC and Simplified Chinese language selection use the hooked GHC-0708280 drawing. The other defaults use the straight UTC-03123 reference. U+31350 E0100 always selects the latter. The second added Adobe-Japan1 entry is the annotation form U+6CE8 E0102. See the [drawing notes](../glyphs/parametric/README.md).
- The protected entries give explicit selectors their own glyph addresses. A localized default cannot subsequently replace a selected form. Vertical punctuation still uses the source vertical drawings. Ordinary text keeps the source language substitutions.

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

The [verification program](verify.py) reopens both TTCs per build and runs OpenType Sanitizer. It compares preserved outlines, metrics, vertical origins, original Han shaping and mixed-script runs. It shapes all 29,301 explicit pairs horizontally and vertically under ja, ko, zh-Hans, zh-Hant, zh-HK and und. This exercises 39,380,544 sequence cases. Language substitutions in the added parts are checked against each expected regional address.

FreeType renders all 1,444,737 supplementary glyph slots across the 14 weight builds at 48 ppem to check for blank output. This counts shared glyphs once per part and weight. The MO comparison measures the Dice coefficient of exported and reference ink masks at 192 ppem with up to two pixels of translation after trimming. The lowest score was 0.97223. This measures fidelity to the reference. It cannot establish historical authenticity, stylistic consistency or small-screen legibility.

The verifier regenerates each newly mapped drawing and checks its serialized CFF charstring or TrueType data along with its advances and origin. For a direct regression test, check out the four 0.111 Regular TTCs and run `python work/unicode/compare_preview.py out`. This compares all nominal and previous selector outlines and metrics in 21 Regular editions across both families, checks that held pairs remain absent and checks for identical sibling outlines involving a new IVS within one collection. It compares exact drawing commands, so small visual differences and mistaken source identifications still require review.

Font and data credits appear in the [notices](../mappings/unicode/NOTICE.txt), [Unicode license](../reports/UNICODE-LICENSE.txt), [additional source directory](../glyphs/extended/) and the [Sans](../../Sans/LICENSE) and [Serif](../../Serif/LICENSE) licenses.
