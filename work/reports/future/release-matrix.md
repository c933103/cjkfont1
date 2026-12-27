# CJKFont1 release matrix

Use each row to plan a style and each column to select an edition. These are targets per applicable weight or variable build before packaging. Counts describe selectable defaults. A collection can contain many defaults and an edition can span several files. For what is downloadable, see the [Unicode preview](../../unicode/README.md).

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

The seven base editions give **10 defaults** per full modern row. HK, SC and TC each have two. JP, KR, MO and KX each have one. The five PUA profiles add **9 defaults**, four provisional. That gives **15 firm + 4 provisional** per row. [Plan MO separately from HK](#macau-and-hong-kong). [SG and MY](#singapore-and-malaysia) remain outside the totals pending evidence of a distinct default. Do not multiply by the six JIS checkpoints.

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
| SG compared with SC | The Singapore teaching list includes 花 and 两. The historical Singapore form guidance for 花 agrees with the three-stroke grass component in the mainland reference. | Assess modern Singapore print defaults separately. |
| MY compared with SC | Malaysia's KSSR teaching table lists 花 and 两 at seven strokes each, consistent with the mainland reference on this measure. | Assess modern Malaysian print defaults separately. |

The total number of differing defaults remains unknown. For a proposed difference, cite the same Unicode input, script/style, source edition and exact chart location on both sides. Separate explicit variants, character choice, stroke order, design details and plain-character defaults. Record missing evidence separately from verified matches. Test fonts against the results only after establishing the expected form.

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

**Keep SG and MY under review separately.** The sources below leave open whether SG, MY and SC ever require different print forms for the same bare code point. Revisit either edition when a reference pair shows a different plain form in a comparable style.

#### Repertoire comparison

The comparison uses the curriculum rows in [Eiso Chan’s IRG N2841, tables SG and MY](https://www.unicode.org/irg/docs/n2841-SGMYIdeographs.pdf#page=12). This individual contribution compiles different curricula and years. Its tables do not prescribe national print defaults.

| Curriculum rows | Distinct code points | Shared | Only in this list |
| --- | ---: | ---: | ---: |
| SG0, Singapore | 1,815 | 1,773 | 42 |
| MY0, [Malaysia](https://www.unicode.org/irg/docs/n2841-SGMYIdeographs.pdf#page=57) | 2,561 | 1,773 | 788 |

To reproduce, group the rows labelled SG0 and MY0 by their UCS value, intersect the sets and compare the RS (radical and residual stroke) fields. All 1,773 shared entries have matching RS values. Different drawings can share the same RS value. Exclude the older source submissions and the UCS source rows from these counts.

#### Source records checked separately

- **Singapore.** [IRG meeting 67, item 4.10](https://unicode.org/irg/docs/n2935-ScheduleAgenda.html) records acceptance of a separate Singapore source property on 26 June 2026. [N2926, proposal (3)](https://www.unicode.org/irg/docs/n2926-SGSource.pdf) proposes moving the original GS-2151 drawing from U+48B4 䢴 to U+9097 邗 after an [earlier glyph correction](https://www.unicode.org/L2/L2022/22054-irgn2545-u48b4g-glyph.pdf). The source change concerns two different characters. It provides no reason to substitute a different default at U+48B4 in an SG face.
- **Malaysia.** The [Malaysian council's N1418, p. 4](https://www.unicode.org/irg/docs/n1418-MalaysiaActivityReport.pdf#page=4) lists 13 local characters missing from two dictionaries. For example, the crab character ⿰虫寻 appears as U+2B2BB in both [MY1](https://www.unicode.org/irg/docs/n2841-SGMYIdeographs.pdf#page=101) and [SG1, RW9232](https://www.unicode.org/irg/docs/n2841-SGMYIdeographs.pdf#page=47). Both entries establish a coverage need. Neither prescribes a different default for that scalar.
- A [Malaysian account of school practice](https://www.orientaldaily.com.my/news/lunjian/2024/10/23/688126) reports alignment with mainland component and stroke-order rules. It also distinguishes textbook Kai from Ming. Compare like styles before treating a difference as regional.

#### Teaching and historical sources

- [Singapore MOE, 2024 Primary 1, lesson 7](https://www.moe.gov.sg/-/media/files/primary/syllabus/2024-character-list-primary-one-chinese.pdf) establishes teaching repertoire. A [historical account of Singapore's 1976 form table](https://huayuqiao.clshk.hk/articles/xieshiya/Simplified/5_XinJiaPoHanZiGuiFan-XP.htm) describes the three-stroke grass component in 花.
- [Malaysian Ministry of Education, KSSR Bahasa Cina SJK(C), mirrored curriculum](https://asiemodel.net/wp-content/uploads/2022/08/3-DSKP-KSSR-SEMAKAN-2017-BAHASA-CINA-TAHUN-2.pdf#page=44), Year 1 character list, seven-stroke row. See also the [Year 1 writing list](https://fliphtml5.com/fndla/bvpw/03_DSKP_KSSR_Tahun_1_Bahasa_Cina_SJKC_08122016/44/).
- [GF 0023–2020](https://jw.beijing.gov.cn/language/bzgf/202105/P020210512414220837538.pdf), entries 0665 (花, 1223235) and 0697 (两, 1253434), is the mainland stroke-order reference. A shared stroke count cannot settle a print-form comparison.
- [L2/26-014](https://www.unicode.org/L2/L2026/26014-singapore-malaysia-ideographs.pdf) draws 55 Singapore and one Malaysian form from historical sources. [UTC decision 186-C16](https://unicode.org/L2/L2026/26003.htm#186-C16) accepted UTC-03604 through UTC-03659 as FutureWS U-source records. Keep those in repertoire research separately from modern defaults.

### Implementation checks

The [0.111 preview](../../unicode/README.md) includes MO in Sans, Serif and Sans Mono. This records past builds only. The comparison script measures compiled outlines and shaping and has no role in deciding which regions need releases. The offline tests check sequence IDs, the two MO base mappings and the per-row edition counts independently of the fonts. Glyph fidelity needs separate visual review.

```sh
python tools/test_future_targets.py
python tools/compare_regional_defaults.py /path/to/Sans-Regular
```
