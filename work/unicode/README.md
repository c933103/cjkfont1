# CJKFont1 Unicode 0.110 preview

This is a build of the main Unicode base. The [specimen](proof.png) comes directly from the compiled collections. The [build workflow](../../.github/workflows/unicode-base.yml) creates downloadable test artifacts for [each run](https://github.com/c933103/cjkfont1/actions/workflows/unicode-base.yml). It has read-only repository access and creates no release.

**Use both named parts of the same edition.** For example, install the Sans Regular TTC and list `CJKFont1 Unicode Sans HK Part 1` first and `CJKFont1 Unicode Sans HK Part 2` second. Single-family applications can pick unrelated fallback fonts. See [installation](INSTALL.txt) and [per-weight measurements and SHA-256 digests](coverage.tsv).

The starting point is the [original Noto base](../reports/target-regular.tsv). Previous growth packages and the Fit, Neighbour and Join studies retain their independent inventories. Previously installed supplements can follow these two parts. This preview adds no private allocations, draft code points, pixel designs or variable-font exports.

## Measured repertoire

The two disjoint parts of each edition together cover **all 20,992 basic CJK unified ideographs and all 6,592 in Extension A**. Each row counts text scalars for one edition, regardless of region. The tables retain U+00AD separately as a layout control. The Han count includes compatibility ideographs.

| Static styles | Weights | Editions | Text scalars | Added vs original of that style | Han | Remaining Han |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sans | 7 | 42 | 45,037 | 228 | 30,316 | 72,683 |
| Sans Mono | 2 | 12 | 45,037 | 228 | 30,316 | 72,683 |
| Serif | 7 | 42 | 44,978 | 202 | 30,257 | 72,742 |

The [Unicode 18 target](../reports/unicode-targets.md) contains 143,448 text scalars and 102,999 Han. Across the three styles the original union grew by 202 scalars, including U+31350. Twenty-six further additions in Sans and Sans Mono already had Serif drawings. The 59 Han still present only in the Sans collections are outside the two completed blocks. Unicode 19 draft changes stay separate.

| Added to all three styles | Scalars |
| --- | ---: |
| Extension H, U+31350 | 1 |
| Ideographic description operators, U+2FFC–2FFF and U+31EF | 5 |
| CJK strokes U+31E4–31E5 and Cantonese Bopomofo U+31BC–31BF | 6 |
| Trigrams and related signs U+2630–2637 and U+268A–268F | 14 |
| Yijing hexagrams U+4DC0–4DFF | 64 |
| Tai Xuan Jing U+1D300–1D356 | 87 |
| Counting rods and tallies U+1D360–1D378 | 25 |

![Actual Regular outlines, selectors and symbols](proof.png)

## Variation coverage

Each of the 96 editions exposes **17,246 distinct registered IVS on 13,312 bases**, up from 14,718 in the original union. The 2026-08-03 [IVD](https://www.unicode.org/ivd/data/2026-08-03/) contains 29,642 distinct pairs, leaving 12,396. The same 2,466 pairs occur in both of the middle Japanese collections below. Count them once.

| Collection | Explicit pairs | Registered pairs |
| --- | ---: | ---: |
| Adobe-Japan1 | 14,684 | 14,684 |
| Moji_Joho | 2,526 | 11,392 |
| Hanyo-Denshi | 2,466 | 13,045 |
| KRName | 36 | 36 |
| CAAPH | 0 | 198 |
| MSARG | 0 | 154 |

Each edition separately maps **425 of 1,063 standardized variation sequences**. These comprise 409 compatibility-ideograph sequences and 16 punctuation sequences. The original union had 381. Text and emoji presentation pairs remain outside these counts.

[Registry evidence](../mappings/unicode/README.md) distinguishes explicit cross-references, individual chart comparisons and provisional JIS-based matches. Coverage counts measure functioning mappings. They do not certify every proposed shape or regional convention.

## Shapes and regional selection

- The new [Sans sources](../glyphs/parametric/sans.tsv) complete U+4DB6–4DBF and U+9FF0–9FFF using selected unmerged Noto strokes. Each target has a shared representative drawing across the defaults, as in the original Serif repertoire. The [IRG references](../mappings/unicode/sans.tsv) identify comparison material. Each listed reference does not have an independently localized form.
- For [U+31350](https://www.unicode.org/charts/PDF/U31350.pdf#page=2), SC and Simplified Chinese language selection use the hooked GHC-0708280 drawing. The other defaults use the straight UTC-03123 reference. U+31350 E0100 always selects the latter. The second added Adobe-Japan1 entry is the annotation form U+6CE8 E0102. See the [drawing notes](../glyphs/parametric/README.md).
- JP, KR, SC, TC and HK keep their ordinary source mappings. The KX development face starts from HK and locks 31 entries from the [earlier selections](../regular/regional.json) and [witness table](../coverage/kx-witnesses.tsv). The remainder has no additional Kangxi claim.
- The protected entries give explicit selectors their own glyph addresses. A localized default cannot subsequently replace a selected form. Vertical punctuation still uses the source vertical drawings. Ordinary text keeps the source language substitutions.

## Build and verify

Use Python 3.12 from the checkout root. The Sans build needs the JP, SC, TC and HK Noto Sans variable TrueType files and the requested OTC. Serif needs its requested OTC. All other build inputs are tracked in this repository. Install the pinned dependencies and run with assertions enabled.

```sh
python -m pip install -r work/unicode/requirements.txt
python work/unicode/build.py Sans Regular out
python work/unicode/build.py Serif Regular out
python work/unicode/verify.py out/coverage.tsv out/*.ttc
python work/unicode/proof.py out out/proof.png
```

The optional proof uses DejaVu Sans, Bold and Mono for labels. To build every weight, use the workflow or the following loop in Bash before verifying the collections.

```sh
for path in {Sans,Serif}/OTC/*.ttc; do
    weight=${path##*-}
    python work/unicode/build.py "${path%%/*}" "${weight%.ttc}" out
done
```

Each collection holds two sets of JP, KR, SC, TC, HK and KX faces. Sans Regular and Bold also include the six Mono defaults in each part. Part 1 holds IICore, the variation bases, the new drawings, non-Han text and the historical overrides. Part 2 holds the remaining Han. Common outlines and metrics are shared within each part. The largest face has 63,226 glyphs, within the 16-bit format limit.

The [verification program](verify.py) reopens each TTC, runs OpenType Sanitizer, checks nominal coverage and directly compares source outlines, advances and vertical origins for retained glyphs. It compares ordinary Han shaping and representative mixed-script runs. Every explicit sequence is shaped in both directions with ja, ko, zh-Hans, zh-Hant, zh-HK and und. The 14 collections together exercise 20,356,992 sequence cases. FreeType checks new artwork at 192 and 384 ppem. These are structural and regression checks. Small-screen hinting, individual drawing review and application-specific fallback remain open.

Font and data credits are in the [notices](../mappings/unicode/NOTICE.txt), [Unicode license](../reports/UNICODE-LICENSE.txt) and the [Sans](../../Sans/LICENSE) and [Serif](../../Serif/LICENSE) licenses.
