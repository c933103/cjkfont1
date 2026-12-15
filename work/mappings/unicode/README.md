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
