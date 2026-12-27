# CJKFont1 release matrix

Use each row to plan a style and each column to select an edition. These are targets per applicable weight or variable build before packaging. Counts describe selectable defaults. A collection can contain many defaults and an edition can span several files. For what is downloadable, see the [Unicode preview](../../unicode/README.md).

## Outline styles × editions

**C** means one conventional default. **C+M** means both the unsuffixed conventional family and the family suffixed `Name and Title Mark`. Both must support the same eleven explicit VS overrides. **P** indicates a provisional Taiwan base for both versions. **Preview** retains an existing standalone MO selection with conventional punctuation only. A dash adds no target.

| Style | JP | JP-GJ | KR | SC | SC-GB | TC | TW-CNS | CBETA | EACC | HK | KX | MO |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Sans | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | Preview |
| Serif | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | Preview |
| Sans Mono | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | Preview |
| Regular Kai | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | — |
| Maru Gothic | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | — |
| POP | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | — |
| Ballpoint handwriting | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | — |

For a full modern row, the six base editions give **9 defaults**. The five PUA profiles give **9 more**, including four provisional defaults. That is **14 firm + 4 provisional**. The three existing MO previews are tracked separately. Do not multiply this by six JIS checkpoints.

The [scope tracker](https://github.com/c933103/cjkfont1/issues/1) reserves eight modern styles and three with region-specific applicability. The eighth modern assignment among Cursive, Kanteiryū, Kointai and Clerical is unresolved. Keep all four styles in design scope. Apply the full row to the eighth once identified. For the other three, use the same column rules for each applicable base. No speculative regional builds are scheduled here.

### Private-use mappings and punctuation

| Named PUA edition | Unicode base | Private inputs | Conventional | Name and Title Mark |
| --- | --- | ---: | --- | --- |
| JP-GJ | JP | 9,425 | Yes | No |
| SC-GB | SC | 106 | Yes | Yes |
| TW-CNS | TC | 25,498 | Yes | Yes |
| CBETA | TC provisionally | 33,907 | Yes | Yes |
| EACC | TC provisionally | 296 | Yes | Yes |

Use [profile source rows](release-profiles.tsv) and the [mapping rules](../legacy-text.md#regional-release-targets). TW-CNS, CBETA and EACC inherit Taiwan's ordinary forms independently. Never merge their PUA mappings. EACC includes 61 current and 235 retired assignments. CBETA includes gaiji, Siddham and Rañjanā. The mark feature consumes zero PUA positions.

Apply the [two-default rule](name-title-mark-release-policy.json) to every HK, TC or SC instance, including new styles, eligible historical faces, subsets, variable axes, weights and all layout-capable [formats](../../formats/README.md). Other bases omit the private mark sequences. Keep historical JIS choices selectable in applicable Japanese-capable styles. Audit the editions separately and supply named faces only where selection requires them. Preserve explicit IVS.

## Seal script × historical defaults

Provide nine independently selectable named faces on ordinary Unicode Han. One combined distribution may include all nine with Qin-standard Small Seal as its initial selection. A combined distribution adds no tenth historical design. Keep the earlier editorial blend of Large Seal sources outside this proposal. Record source, period and reconstruction or fallback per glyph.

| Named face | Default of combined family | Proposed private language tag |
| --- | --- | --- |
| Qin-standard Small Seal | Yes | `zh-x-cjkf1-small` |
| Transmitted Zhouwen | No | `zh-x-cjkf1-zhou` |
| Pre-unification Qin | No | `zh-x-cjkf1-qin` |
| Qi | No | `zh-x-cjkf1-qi` |
| Chu | No | `zh-x-cjkf1-chu` |
| Yan | No | `zh-x-cjkf1-yan` |
| Han (韓) | No | `zh-x-cjkf1-han` |
| Zhao | No | `zh-x-cjkf1-zhao` |
| Wei | No | `zh-x-cjkf1-wei` |

These private BCP 47 examples require an explicit mapping to the named face in a supporting application or stylesheet. [OpenType language systems](https://learn.microsoft.com/en-us/typography/opentype/spec/languagetags) and BCP 47 tags differ. A collection alone cannot enforce this mapping. Keep direct face selection available. Test tag switching and fallback, and check that copied text preserves the original characters. No modern region or PUA is implied by a historical state.

## Pixel designs × formats

| Native design | BDF | Installable bitmap companion |
| --- | --- | --- |
| 8 px | 8 px strike | TrueType with 8 px EBDT/EBLC |
| 10 px | 10 px strike | TrueType with 10 px EBDT/EBLC |
| 12 px | 12 px strike | TrueType with 12 px EBDT/EBLC |

Defer expansion into regional pixel editions. Preserve the current HK work. Any HK, TC or SC strike that ships requires both verified layout-capable defaults. A raw BDF alone cannot implement contextual marks.

## Evidence for MO, SG and MY

In [0.111 Sans Regular](../../unicode/coverage.tsv), **227 of 102,999** nominal Han outlines differ between HK and MO (0.2204%). All are in the 348 [MSCS Han defaults](../../mappings/unicode/mscs.tsv), leaving 121 of those identical. The same 227 differed when the 348 were shaped individually with zh-HK and zh-MO. Examples include 乸, 倩 and 兑. Exact drawing differences include donor styling. The [MO reference](../../unicode/README.md) uses Hei_MSCS. This comparison cannot identify how many differences are required by orthography.

In the SC face, horizontal glyph IDs and clusters for all four Han parts matched for zh-CN, zh-SG and zh-MY. Use SC for simplified text in SG and MY pending evidence for distinct modern defaults. No new SG or MY edition is scheduled. The [Singapore reform history](https://culturepaedia.singaporeccc.org.sg/language-education/simplified-chinese-characters-in-singapore/) and [L2/26-014](https://www.unicode.org/L2/L2026/26014-singapore-malaysia-ideographs.pdf) document historical usage. The latter proposes 55 Singapore forms and one Malaysian form for repertoire review. Reassess present-day layout and local forms independently of that proposal.

Reproduce with fontTools and uharfbuzz using the extracted, checksum-matched Sans Regular TTC pair.

```sh
python tools/compare_regional_defaults.py /path/to/Sans-Regular
python tools/test_future_targets.py
```
