# CJKFont1 release matrix

Use each row to plan a style and each column to select an edition. These are targets per applicable weight or variable build before packaging. Counts describe selectable defaults. A collection can contain many defaults and an edition can span several files. For what is downloadable, see the [download guide](../../../CJKFont1/Unicode/README.md).

## Published previews

| Release | Included rows | Base defaults shipped | PUA profiles shipped |
| --- | --- | --- | --- |
| [Unicode 0.113](https://github.com/c933103/cjkfont1/releases/tag/v0.113-ntm-preview1) | Sans and Serif at seven weights each, Sans Mono at Regular and Bold | Ten per style and weight across 28 ZIPs | None |
| [Compact Sans Regular](https://github.com/c933103/cjkfont1/releases/tag/v0.111-compact-preview1) | Standalone OTF subset at one weight | Ten in seven regional ZIPs | None |

Both releases include MO as a separate choice and use SC for SG and MY. The 0.113 collections bundle MO with the conventional faces. Compact provides its own MO archive. Variable fonts, other styles, historical selections, private profiles and pixel strikes have separate targets below.

## Outline styles × editions

**C** means one conventional default. **C+M** means both the unsuffixed conventional family and the family suffixed `Name and Title Mark`. Both must support the same eleven explicit VS overrides. **P** indicates a provisional Taiwan base for both versions.

| Style | JP | JP-GJ | KR | SC | SC-GB | TC | TW-CNS | CBETA | EACC | HK | MO | KX |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Sans | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | C |
| Serif | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | C |
| Sans Mono | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | C |
| Regular Kai | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | C |
| Maru Gothic | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | C |
| POP | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | C |
| Ballpoint handwriting | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C | C |

The seven base editions give **10 defaults** per full modern row. HK, SC and TC each have two. JP, KR, MO and KX each have one. The five PUA profiles add **9 defaults**, four provisional. That gives **15 firm + 4 provisional** per row. [Plan MO separately from HK](#macau-and-hong-kong). Use SC for [SG and MY](#singapore-and-malaysia) without additional editions. Do not multiply by the six JIS checkpoints.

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

## Regional release decisions

| Region | Verified external evidence | Release decision |
| --- | --- | --- |
| MO compared with HK | HKSCS-2016 and MSCS-2020 show different base forms for at least U+237C2 and U+8534. | Include MO as a separate regional release in every full modern row. |
| SG compared with SC | The sole shared SG/G entry in the pinned Unicode draft has matching source forms. | Use SC. |
| MY compared with SC | Malaysia has no Unicode source column. The published samples below show no distinct Malaysian default. | Use SC. |

For a proposed difference, cite the same Unicode input, script/style, source edition and exact chart location on both sides. Separate explicit variants, character choice, stroke order, design details and plain-character defaults. Record missing evidence separately from verified matches. Test fonts against the results only after establishing the expected form.

### Macau and Hong Kong

**Release MO separately.** A reader selecting the Macau face must get the Macau form for plain text without adding a language tag or a variation selector. A shared HK default would give the wrong reference form for at least the two inputs below. Offering only an alternate through IVS would require changing the text.

Give MO its own family or selectable face for each applicable style, weight and format, including inside collections. MO has one conventional default under the [mark policy](name-title-mark-release-policy.json). It has no separate PUA profile. Preserve standard MSARG sequences in both HK and MO.

#### Plain-character differences in the printed charts

MSCS §1.1.3.3 explicitly associates the bare code point and the indicated base IVS with one drawing. Compare that drawing with the HKSCS character chart. These examples establish different reference defaults for the same input, without prescribing every commercial font's design.

| Plain input | Hong Kong, HKSCS-2016 | Macau, MSCS-2020 |
| --- | --- | --- |
| 𣟂 U+237C2 | [H-FCF0, PDF p. 56](https://www.ccli.gov.hk/doc/e_hkscs_2016.pdf#page=56) has a dot inside the lower-right hook. | [MA-FCF0, printed p. 15](https://www.unicode.org/ivd/msarg/MSCS-2020_zh.pdf#page=17) omits that dot. The plain form matches E0100. [Appendix §2.3, row 40](https://www.unicode.org/ivd/msarg/MSCS-2020_zh.pdf#page=30) shows the dotted alternative with E0101. |
| 蔴 U+8534 | [H-8F77, PDF p. 43](https://www.ccli.gov.hk/doc/e_hkscs_2016.pdf#page=43) uses two 木 forms inside 广. | [MA-8F77, printed p. 14](https://www.unicode.org/ivd/msarg/MSCS-2020_zh.pdf#page=16) uses the paired 𣏟 form inside 广. The plain form matches E0103. |

**Release check.** Compare both bare inputs in HK and MO with language tagging off. Then shape U+237C2 with U+E0100 and U+E0101 and U+8534 with U+E0103 and U+E0104. Each explicit sequence must keep its registered form in both faces, even when the default changes.

As a control, the same two pages for U+8534 show matching base structure for 衆 U+8846 (H-8FBC and MA-8FBC) despite two registered Macau alternatives.

#### Repertoire and registered variants

The [Macau government's September 2026 report](https://www.unicode.org/irg/docs/n2938-MacaoSARActivityReport.pdf) counts 443 MSCS entries, including 427 Han entries and 16 symbols. The [2020 table](https://www.unicode.org/ivd/msarg/MSCS-2020_zh.pdf) is an earlier 442-entry edition. Use its appendix for the registered forms, along with the [Unicode MSARG registry](https://www.unicode.org/ivd/msarg/MSARG_20201106_154.txt) and [identifier definitions](https://unicode.org/ivd/pri/pri418/). Group registered sequences by Unicode base and the identifier of its base record.

| Base source | Base records | Additional ME variants | Total IVS |
| --- | ---: | ---: | ---: |
| MA (HKSCS) | 42 | 46 | 88 |
| MB (Big Five) | 17 | 17 | 34 |
| MC (Macau vertical extension) | 1 | 1 | 2 |
| MD (Macau horizontal extension) | 15 | 15 | 30 |
| Total | 75 | 79 | 154 |

- **倩 U+5029**, MSCS printed p. 22, row 2. The Big Five base uses E0103. The alternative uses E0104. The lower right part changes from a 月-like form to a 円-like form.
- **衆 U+8846**, MSCS printed p. 25, row 10. [HKSCS-2008](https://www.ccli.gov.hk/doc/e_hkscs_2008.pdf) position 8FBC maps to U+8846. MSARG assigns E0107 to the base and E0108 and E0109 to two alternatives.

The [Hong Kong reference](https://www.ccli.gov.hk/tc/download/reference_glyphs.html) distinguishes Kai and Song and separates minor stylistic differences from changes of form. For a same-style comparison of plain characters, check the reference against a Macau source explicitly addressing the unselected glyph. A registered alternate alone does not establish that preference.

### Singapore and Malaysia

**Use the SC edition for simplified Chinese in Singapore and Malaysia.** Neither gets a separate default, a combined SG–MY family or an extra release slot. Keep both regions’ character coverage and explicit variant requirements. The existing SC conventional and Name and Title Mark editions serve both. This project decision does not claim that every local typeface is identical.

#### What the Unicode charts distinguish

Unicode can show multiple reference glyphs for one scalar. The [source properties](https://www.unicode.org/reports/tr38/) record where a character was submitted. [Chapter 18](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-18/) explains Han unification and [Chapter 24](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-24/) explains the role of representative glyphs. A source column can show a matching drawing. An absent column gives no local drawing to compare.

| Source comparison | Result of checking the source files and drawings |
| --- | --- |
| HK and MO | Unicode 18 has separate H and M records for both [Macau examples](#macau-and-hong-kong). The differences in the published local charts justify the split. |
| SG in Unicode 18 | 225 GS-prefixed references sit inside the G property. No separate SG column exists in this edition. |
| SG in the Unicode 19 draft | 226 SG records. The same 225 carry over with the same source suffix. Only U+9097 邗 has both SG and G records. The original Singapore drawing and mainland drawing both use 干 on the left and 阝 on the right. |
| MY | No Malaysian source property in the [IRG source register](https://unicode.org/irg/prefixes.html). M means Macao. The lack of a Malaysian column cannot establish a match with SC. |

For U+9097, compare **SG-2151** (formerly GS-2151) with **G0-5A75**. [IRG N2545, p. 1](https://www.unicode.org/L2/L2022/22054-irgn2545-u48b4g-glyph.pdf#page=1) prints both reference drawings under their earlier assignments. [N2926, item 3](https://www.unicode.org/irg/docs/n2926-SGSource.pdf) identifies the original Singapore drawing to move. Unicode 18 already gives U+48B4 䢴 the distinct reference GKX-1268.18. Keep those characters separate. [IRG meeting 67, item 4.10](https://unicode.org/irg/docs/n2935-ScheduleAgenda.html) records acceptance of the Singapore source for the next edition.

Reproduce the source comparison with [Unicode’s pinned tables](https://github.com/unicode-org/unicodetools/tree/243a758f24ad7d9a900235c580d3ac97de8668e8/unicodetools/data/ucd) at `243a758f24ad7d9a900235c580d3ac97de8668e8`. Run `python tools/audit_irg_defaults.py /path/to/unicodetools/unicodetools/data/ucd`. The [script](../../../tools/audit_irg_defaults.py) identifies comparable records. The visual findings come from the linked pages.

#### Printed examples checked for the same input

The table compares component shapes visible in the printed pages. The mainland column identifies entries in the [2011 Chinese curriculum, Appendix 5](https://oss.simiyun.cn/upload/20221115/8f722fdd4df148ef97f1aa5b0bd225a1.pdf). The Singapore column gives lesson and item in [Punggol Cove Primary School’s 5A Foundation Chinese list](https://www.punggolcovepri.moe.edu.sg/files/5A%20FCL%20.pdf). The Malaysian forms appear in the [Ministry of Education’s Year 1 KSSR draft, printed p. 14](https://www.jiazong.com.my/images/KSSR/2011_first_year_syllabus_subjects/First_Year_Chinese.pdf#page=18), except where noted. These examples show usage. They do not define national font requirements or resolve fine differences between Kai and Song.

| Input | Mainland entry | Singapore lesson/item | Malaysian example | Structure visible in each cited sample |
| --- | --- | --- | --- | --- |
| 青 U+9752 | [1463](https://oss.simiyun.cn/upload/20221115/8f722fdd4df148ef97f1aa5b0bd225a1.pdf#page=63) | [4/7](https://www.punggolcovepri.moe.edu.sg/files/5A%20FCL%20.pdf#page=2) | Year 1 | 月-shaped lower part with two internal horizontal strokes |
| 清 U+6E05 | [1467](https://oss.simiyun.cn/upload/20221115/8f722fdd4df148ef97f1aa5b0bd225a1.pdf#page=63) | [2/10](https://www.punggolcovepri.moe.edu.sg/files/5A%20FCL%20.pdf#page=1) | Year 1 | Same lower part in 青 beside 氵 |
| 睛 U+775B | [899](https://oss.simiyun.cn/upload/20221115/8f722fdd4df148ef97f1aa5b0bd225a1.pdf#page=58) | [2/3](https://www.punggolcovepri.moe.edu.sg/files/5A%20FCL%20.pdf#page=1) | Year 1 | Same lower part in 青 beside 目 |
| 请 U+8BF7 | [1471](https://oss.simiyun.cn/upload/20221115/8f722fdd4df148ef97f1aa5b0bd225a1.pdf#page=64) | [5/4](https://www.punggolcovepri.moe.edu.sg/files/5A%20FCL%20.pdf#page=2) | Year 1 | Same lower part in 青 beside 讠 |
| 菜 U+83DC | [151](https://oss.simiyun.cn/upload/20221115/8f722fdd4df148ef97f1aa5b0bd225a1.pdf#page=51) | [4/7](https://www.punggolcovepri.moe.edu.sg/files/5A%20FCL%20.pdf#page=2) | Year 1 | A continuous horizontal across the grass component above 采 |
| 这 U+8FD9 | [2355](https://oss.simiyun.cn/upload/20221115/8f722fdd4df148ef97f1aa5b0bd225a1.pdf#page=72) | [1/13](https://www.punggolcovepri.moe.edu.sg/files/5A%20FCL%20.pdf#page=1) | Year 1 | One dot on the movement component beside 文 |
| 递 U+9012 | [355](https://oss.simiyun.cn/upload/20221115/8f722fdd4df148ef97f1aa5b0bd225a1.pdf#page=53) | — | [Year 6, printed p. 24](https://skorminda.com/wp-content/uploads/2020/07/DSKP-KSSR-Bahasa-Cina-SJK-Tahun-6.pdf#page=34) | One dot on the movement component beside 弟 |

#### Local character coverage

Singapore’s [1976 form guidance, as described in a historical account](https://huayuqiao.clshk.hk/articles/xieshiya/Simplified/5_XinJiaPoHanZiGuiFan-XP.htm), also illustrates the joined grass component in 花, visible in [mainland entry 704](https://oss.simiyun.cn/upload/20221115/8f722fdd4df148ef97f1aa5b0bd225a1.pdf#page=56) and the Malaysian Year 1 list above.

The [Malaysian council’s N1418, p. 4](https://www.unicode.org/irg/docs/n1418-MalaysiaActivityReport.pdf#page=4) lists 13 characters and describes a crab character using the components 虫 and 寻. [N2841, SG1](https://www.unicode.org/irg/docs/n2841-SGMYIdeographs.pdf#page=47) and [MY1](https://www.unicode.org/irg/docs/n2841-SGMYIdeographs.pdf#page=101) show U+2B2BB 𫊻 with that structure. The [Unicode 18 chart, p. 2768](https://www.unicode.org/Public/18.0.0/charts/PDF/U2A700.pdf#page=40) shows only GCH-5285.14 at that scalar. The glyph also has 虫 on the left and 寻 on the right. This is an example of local use that the chart does not label separately.

[L2/26-014](https://www.unicode.org/L2/L2026/26014-singapore-malaysia-ideographs.pdf) draws 55 Singapore and one Malaysian form from historical sources. [UTC decision 186-C16](https://unicode.org/L2/L2026/26003.htm#186-C16) accepted UTC-03604 through UTC-03659 as FutureWS U-source records. Keep those in repertoire research separately from modern defaults.

### Implementation checks

The [0.111 preview](../../unicode/README.md) includes MO in Sans, Serif and Sans Mono. This records past builds only. The comparison script measures compiled outlines and shaping and has no role in deciding which regions need releases. The offline tests check sequence IDs, the two MO base mappings and the per-row edition counts independently of the fonts. Glyph fidelity needs separate visual review.

```sh
python tools/test_future_targets.py
python tools/compare_regional_defaults.py /path/to/Sans-Regular
```
