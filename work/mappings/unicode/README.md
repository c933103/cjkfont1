# Unicode mapping evidence

[Common links](forms.tsv) and [Sans links](sans.tsv) assign unencoded form IDs to ordinary characters or selector pairs. The second file records the IRG references available for comparison, including multiple sources for some characters. For U+31350 the common link supplies the hooked G form. [Resolution](../../unicode/repertoire.py) supplies the straight form through the original Japanese U+793A E0100 mapping. The Adobe-Japan1 registry identifies both explicit sequences as CID+19130.

## Sequence sources

- [Compatibility records](compat.tsv) reproduce the 1,002 named CJK compatibility mappings from Unicode 18 StandardizedVariants.txt. Retain an original variation mapping first, including a default UVS resolved in the source face. Otherwise require both the base and the exact named compatibility character in that face. The builder never derives a glyph from normalization.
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
