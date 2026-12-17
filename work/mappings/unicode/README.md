# Unicode mapping evidence

[Common links](forms.tsv) and [Sans links](sans.tsv) assign unencoded form IDs to ordinary characters or selector pairs. The second file records the IRG references available for comparison, including multiple sources for some characters. For U+31350 the common link supplies the hooked G form. [Resolution](../../unicode/repertoire.py) supplies the straight form through the original Japanese U+793A E0100 mapping. The Adobe-Japan1 registry identifies both explicit sequences as CID+19130.

## Sequence sources

- [Compatibility records](compat.tsv) reproduce the 1,002 named CJK compatibility mappings from Unicode 18 StandardizedVariants.txt. Retain an original variation mapping first, including a default UVS resolved in the source face. If the original face contains both the base and named compatibility character, keep its exact donor. The 0.112 additions use the equivalent regional source from the Han bank when the scalar lives in a separate part. The builder never derives a glyph from normalization.
- [MJ links](mj.tsv) record the base, new selector, existing JP donor selector on that same base, MJ ID, any Hanyo-Denshi ID and evidence. A dash means no shared Hanyo-Denshi registration. The source identifiers remain reviewable without a particular compiled font.
- Of the 2,526 MJ links, 89 have the standardized and ideographic pair on the same MJ row with a matching compatibility scalar. Another 2,435 use a unique class-0 JIS X 0213 position among all 58,862 rows. The implemented scalar and JIS-2004 decoding must agree. The pinned Adobe CMap must identify a registered CID for the base and the selected Noto JP glyph must match the original JP default. These are provisional identity matches. A JIS position alone cannot certify the precise design.
- Two additional links compare [Adobe-Japan1](https://www.unicode.org/ivd/data/2026-08-03/IVD_Charts_Adobe-Japan1.pdf) and [Moji_Joho](https://www.unicode.org/ivd/data/2026-08-03/IVD_Charts_Moji_Joho.pdf) chart forms. Compare CID+3056 with MJ025760 for the one-dot form of 辻, and CID+1481 with MJ022335 for the lower component of 葛. The alternate forms MJ025761 and MJ022336 follow the JIS rule. Both pairs appear in the [specimen](../../unicode/proof.png).
- [IICore](iicore.txt) lists 9,810 ordinary bases that stay in Part 1. The [IVD ranges](../../reports/ivd-targets.tsv) and [Unicode target](../../reports/targets-18.0.0.tsv) bound the allowed additions.

## Reproduce the data

The regular build reads the checked-in tables offline. To reproduce the generated tables from the pinned input versions, run the following commands in the repository root. The [script](../../unicode/registry.py) checks all source hashes, validates the manually maintained Sans reference list and writes to a separate directory.

```sh
python work/unicode/registry.py cache/unicode rebuilt
for name in compat.tsv mj.tsv iicore.txt; do
    cmp "work/mappings/unicode/$name" "rebuilt/$name"
done
```

The MJ list is an IPA work. The adapted MJ table carries [CC BY-SA 2.1 JP](https://creativecommons.org/licenses/by-sa/2.1/jp/). See [attribution and notices](NOTICE.txt), the [MJ source](https://moji.or.jp/mojikiban/mjlist/) and [Unicode license](../../reports/UNICODE-LICENSE.txt).

## Additional Unicode 0.111 evidence

- [Hong Kong](hk.tsv) links the 11 missing characters. The complete [local inventory](../../regular/hk-inventory.txt) covers 5,033 current scalar entries from the [DPO JSON](https://www.digitalpolicy.gov.hk/open_data/ccli/HKSCS2016.json), including [four post-2016 approvals](https://www.ccli.gov.hk/en/hkscs/what_is_hkscs.html). The four additional Big5 inputs 8862, 8864, 88A3 and 88A5 are U+00CA or U+00EA followed by U+0304 or U+030C. See [HKSCS-2016 Table 1, page i-52](https://www.ccli.gov.hk/doc/e_hkscs_2016.pdf#page=67). U+270F0 and the former U+2F9B2 are both addressable.
- [Macao](mscs.tsv) transcribes the standard Unicode fields for all 443 numbered [MSCS records](https://ga.gov.mo/macao-ga-portal/_spaces/DAGE/2024/03/Detailed-Information-of-the-MSCS-Characters_20230711.pdf) (SHA-256 `d101e20cb31db8e6cebf33b2452806b85d15a8cd7c732dde7cfc3cbf303a734e`). Retain 348 nominal Han, 16 other scalars and 79 additional variants. Of the 348, 75 also have explicit [MSARG](https://www.unicode.org/ivd/msarg/) base selectors and four have compatibility sequences. A dash marks an absent field or a non-Han entry using the existing Noto drawing. Private aliases are excluded.
- [Noto CJK](noto-cjk.txt) records the union of the 14 original static collections at [f8d1575](https://github.com/notofonts/noto-cjk/commit/f8d157532fbfaeda587e826d4cd5b21a49186f7c). All 44,836 values, including soft hyphen, are required in each edition. The Android, Google Fonts, variable collections and Regular regional subsets in that source revision add no scalars.
- [Additional Han](han.tsv.xz) is XZ-compressed, tab-separated UTF-8. Each base has a default form and five optional regional links. A dash uses the shared default. The builder retains existing drawings first. It uses the extra links only for missing characters. Regional links require both an [IRG source](../../reports/regional-targets-by-source.tsv) in Unicode 18 and a named GlyphWiki skeleton with the matching suffix (J, K, G, T, H). IRG membership by itself cannot certify the drawing. The regional columns contain 23,510 JP, 3,200 KR, 23,262 SC, 6,620 TC and zero HK links. Some refer to the shared default. The entire H-source repertoire is already in the first two parts. MO and KX use HK fallback outside their own recorded selections.

Run `python work/unicode/sources.py` to check the links, source IDs and Macao reference against the pinned font and registered sequences. The [drawing notes](../../glyphs/extended/README.md) explain the source files.

## Variation sequences in 0.112

The [IVS inventory](ivs-gaps.tsv) has one row per missing **base + selector** in the published 0.111 Regular fonts. It includes both Japanese identifiers on each of the 7,401 shared rows. The other rows comprise 1,465 Moji_Joho-only pairs, 3,178 Hanyo-Denshi-only pairs and 198 CAAPH pairs. The [SVS inventory](svs-gaps.tsv) separately records all 635 standardized gaps within the Unicode 18 project target. Rows marked `add` supply the current build. All other rows stay unencoded.

| Evidence or decision | Distinct pairs | How to interpret it |
| --- | ---: | --- |
| IVS added | 10,883 | The full registered pair has a named source. Available index checks agree. Of these, 9,845 have a matching secondary index in the same dataset and 1,038 have only the pair as the lookup key. |
| IVS held for index review | 1,337 | The pair and an index entry resolve to different skeletons. Review the registration chart before choosing a form. |
| IVS held for a distinct drawing | 21 | The source collapses siblings within a collection. Obtain a distinct source or draw the missing distinction. This is a pair count, not a count of drawings needed. |
| IVS held for prior donor review | 1 | U+92CC E0103 resolves to the same source as the provisional Adobe donor for U+92CC E0101. Resolve the old identity first. |
| SVS added | 590 | Use the exact compatibility scalar in Unicode 18 and that scalar's existing regional form ID. |
| SVS held for design review | 45 | Non-compatibility forms need their own evidence, metrics and vertical treatment. |

### Identity and drawing evidence

- **Exact registry identity.** The [IVD sequence list](https://www.unicode.org/ivd/data/2026-08-03/IVD_Sequences.txt) explicitly registers U+3404 E0100 as both MJ000008 and IA0103, and U+3404 E0101 as both MJ000007 and KS152700. Each pair gets one mapping. U+3404 E0102 is MJ068055 alone. The [Regular specimen](../../unicode/proof.png) shows the three forms.
- **Direct drawing source.** Resolve the exact GlyphWiki name for the pair. Follow only untransformed, whole-glyph references and retain the chain in `path`. The terminal name points to an independent [stroke source](../../glyphs/extended/README.md#selector-drawing-sources-for-0112). Of the new IVS, 2,066 use an existing source ID and 8,817 use an additional ID. Some IDs serve more than one collection. Secondary lookups compare MJ with `jmj-` and HD prefixes KS, TK and JT with `koseki-`, `toki-` and `juki-` where present. These are checks within GlyphWiki. They do not independently validate a particular shape.
- **Cross-collection candidates.** `same_root_AJ` records 2,776 candidates where a same-base Adobe-Japan1 sequence ends at the same skeleton. Of these, 2,555 passed the other checks. A common root does not authorize replacing the new drawing by the Noto CID. For example, Hanyo-Denshi U+4E2D E0102 and CAAPH U+4E2D E0104 share source g00160215 while U+4E2D E0103 uses g00013543. The two CAAPH forms differ by the lower-right stroke.
- **Prior provisional identities.** The [JIS comparison](jis-audit.tsv) retains all 2,435 provisional entries without changing their donors. A unique same root was found for 2,301. Another 132 have different roots, U+6E23 E0103 has multiple Adobe matches and U+6B21 E0103 points to a different Adobe selector (E0102 instead of E0100). None of these comparisons upgrades a JIS match to confirmed design identity. The 89 explicit compatibility links and two earlier chart comparisons remain separate.
- **Standardized forms.** For example, U+349E FE00 uses U+2F80C. A protected copy uses the same regional source that supplies the compatibility scalar. Subsequent language substitutions cannot redirect this selection. The old mappings, including Macao's overrides, take precedence.

### Reproducing the inventories

Run [inventory.py](../../unicode/inventory.py) with Python assertions enabled. Check out both Regular TTCs per family and the coverage table from [0.111](../../../CJKFont1/Unicode/0.111/). Use the pinned `ivd` and `svs` inputs from [registry.py](../../unicode/registry.py) and the [pinned GlyphWiki archive](../../glyphs/extended/README.md#selector-drawing-sources-for-0112) as `dump.tar.gz` in the same cache. The archive is rolling. The committed tables and component sources are sufficient for the offline font build.

```sh
python work/unicode/inventory.py cache/unicode rebuilt
for name in ivs-gaps.tsv svs-gaps.tsv jis-audit.tsv; do
    cmp "work/mappings/unicode/$name" "rebuilt/$name"
done
cmp work/glyphs/extended/variants.tsv.xz rebuilt/variants.tsv.xz
python work/unicode/sources.py
```

See [credits and data terms](NOTICE.txt). The adapted JIS comparison retains CC BY-SA 2.1 JP. The IVD and standardized sequence records follow the Unicode license. The drawing sources follow the GlyphWiki data license. The derived fonts use OFL 1.1.
