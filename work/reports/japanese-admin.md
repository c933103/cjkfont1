# Japanese administrative character coverage

**The primary target is the full published 行政事務標準文字 (MJ+) repertoire.** CJKFont1 also targets full 住基ネット統一文字 support with 住基ネット明朝 compatibility and the full 戸籍統一文字 repertoire. All three targets remain incomplete.

The [Digital Agency](https://www.digital.go.jp/policies/local_governments/character-specification) describes a phased transition to common municipal output. The new repertoire builds on 文字情報基盤 (MJ). The agency allows transitional use of older character sets, codes and fonts in 戸籍 and 戸籍の附票 systems that retain the correspondence to the standard. A modern replacement can differ visually from the original. Readers of archived documents need both forms.

## What counts as coverage

Use the [published glyph list and change history](https://www.digital.go.jp/policies/local_governments/character-specification) as the authority for each release. The current project reference is the list published on 2026-03-24. Record additions, retirements and changed mappings when adopting a revision. Preserve prior mappings for old documents.

The [machine-readable targets](japanese-admin-targets.tsv) distinguish current coverage from earlier measurements. The table below retains the [MJ+ 1.0 breakdown, pages 28–29](https://www.digital.go.jp/assets/contents/node/basic_page/field_ref_resources/bf0a720a-54b1-4dd0-bd46-9334449a1b52/31fb0ee4/20240402_meeting_local-governments-character-operation_outline_01.pdf#page=28) as a versioned reference. The counts below describe source entries. They overlap with Unicode, JIS and legacy repertoires and cannot be added to the project's Han count.

| Inventory | Reference entries | Required checks |
| --- | ---: | --- |
| 文字情報基盤 · 漢字 | 58,862 | Preserve all MJ records. Verify implemented UCS, compatibility ideographs, Moji_Joho IVS and SVS separately for each ID. Resolve records without an implementation explicitly. |
| 変体仮名 | 463 | Check the [MJ kana table Ver.002.01](https://moji.or.jp/mojikiban/mjlist/) and [voiced kana chart](https://moji.or.jp/wp-content/mojikiban/2019/05/f0216ed4b3bf8599632bf32259275e18.html). Respect documented mergers and test prescribed sequences with U+3099 and U+309A. |
| Initial GJ cohort | 9,175 | Resolve each GJ ID against the applicable official mapping and reference drawing. Check the provisional Plane 16 code and subsequent standard mappings where available. |
| 非漢字 | 1,339 | Include JIS X 0213 Annexes 4 and 5. Test the [25 combining positions](https://www.digital.go.jp/assets/contents/node/basic_page/field_ref_resources/4748d2a4-45c7-45de-a55f-dfac4cb04a70/1d9e2ee1/20250327_policies_local_governments_specification_outline_01.pdf#page=6) as sequences, including positioning in both directions. |

The initial audit builds **68,037 candidate records** from the MJ kanji workbook and two matching GJ ID lists. Keep that audit as a historical measurement. The current kana, combinations, non-kanji and reference drawings still need individual verification. The additional Mincho font alone covers only the additions. A usage-based subset or a vendor font cannot establish complete coverage.

## Current official GJ coverage target

Cover all **9,420** entries in the [GJ manifest](future/gj.tsv). The Digital Agency's 24 March 2026 list and change history include the original 9,175 entries for 1 April 2026 and 245 additional 登記統一文字 entries (GJ009176–GJ009420) targeted for fiscal 2027. The [18 August 2026 package](https://www.digital.go.jp/policies/local_governments/character-specification) provides all 9,420 provisional codes. The first 9,175 agree with DWPI 4.10. A dash in the manifest means no link recorded in this comparison.

Of the 245 additions, 75 registry numbers have exact, unsuffixed TK identifiers in the August 2026 Hanyo-Denshi registry. For instance, GJ009176 is U+1007BE in this profile and TK01000070 has the registered pair U+2000B U+E0102. Inspect both drawings before converting. Preserve source IDs, including when an older sequence is deprecated for new text.

The published chart lists 58,843 MJ kanji entries and 286 hentaigana entries. Retain the [19 additional MJ workbook IDs](future/mj-legacy.tsv) without an implementation for legacy documents. Counting kana entries separately from voiced sequences avoids losing the earlier coverage requirements. Track the [wider family-register inventories](future/README.md) independently of MJ+.

## Legacy documents and migration

Audit each source against its own versioned inventory, including non-kanji, documented private-use codes, and records that have no unique MJ correspondence. The [Ministry of Justice description](https://www.moj.go.jp/content/001371840.pdf#page=64) explains the separate numbering of kanji and non-kanji in 戸籍統一文字.

The [MJ workbook Ver.006.02](https://moji.or.jp/mojikiban/mjlist/) links 55,270 rows to 戸籍統一文字番号 and 19,563 to 住基ネット統一文字コード. **16,017 rows carry both identifiers** and 46 carry neither. These are links in the workbook. Neither column gives a complete independent legacy inventory.

For example, 戸籍 `155960` and 住基ネット `J+B290` both link to `MJ001588`, whose IVS is `U+3AE0 U+E0100`. Preserve the original source ID for round trips. See the [PUA and IVS guide](../PUA-and-IVS.md#japanese-administrative-characters) for the Unicode conflict.

- Preserve the source identifier, version, original input and expected drawing alongside the modern mapping. Record exact matches, accepted unifications, lossy substitutes, ambiguous matches and unresolved records separately.
- Check exact forms in each applicable style, weight and format, horizontally and vertically. Test selectors, copy and paste, and fallback across font parts. An accepted migration substitute cannot pass an exact legacy glyph test.
- Use explicitly named compatibility fonts or conversion with a known source encoding when values collide. Keep ordinary Unicode mappings unchanged. Neither the experimental Chinese Marks mapping nor a numeric offset from a GJ ID defines an administrative code.
- Follow the [August 2026 technical report, sections 2–5](https://www.digital.go.jp/assets/contents/node/basic_page/field_ref_resources/f3a1de20-1f15-44fd-ade8-4e0e9eb52e8b/6d41781f/20260807_policies_local_govarnments_outline_01.pdf). Key records by stable GJ ID. Keep provisional codes within systems sharing the same mapping by agreement. For outside recipients use a suitable rendered document or a documented substitute and disclose any loss.

## Original JP Regular measurements

[Per-face results](japanese-admin-regular.tsv) count direct character map entries and exact variation pairs. The tested collections are the original sources identified in the [reproduction notes](../PUA-and-IVS.md#reproduce-the-counts). These tests do not assess glyph accuracy or later expanded builds.

| Access path | Targets | Sans | Sans Mono | Serif |
| --- | ---: | ---: | ---: | ---: |
| MJ implemented UCS | 52,607 | 25,125 | 25,125 | 25,078 |
| Moji_Joho IVS | 11,384 | 0 | 0 | 0 |
| MJ SVS | 89 | 89 | 89 | 89 |
| GJ private codes in each tested profile | 9,175 | 0 | 0 | 0 |

A record can have several access paths. **19 MJ rows** have no implemented UCS, IVS or SVS field. Retain them for review of documented duplicates and other exceptions. The associated UCS column alone cannot establish an implementation.

The two DWPI-derived tables agree on all GJ identifiers but differ on **GJ006762**. DWPI 4.10 gives `U+10C27F` and DWPIex 1.20 gives `U+ECCF`. The August 2026 official font confirms U+10C27F. Retain U+ECCF only in the DWPIex profile. Neither the shared substitute 荵 nor a code found in a vendor table proves that the correct form will render.

## Reproduce the audit

Use Python 3.12 and fontTools. Obtain the MJ Ver.006.02 workbook above and the two DWPI-derived text files from the pinned tofurengo revision, [DWPI 4.10](https://github.com/jp-rad/tofurengo/blob/4d69ab71d56545de06fcb2c9562e52659497551d/glyph/mj_plus_v4_10/src/tofurengo_data/mj_plus/v4_10/data_mj_plus_v4_10.py) and [DWPIex 1.20](https://github.com/jp-rad/tofurengo/blob/4d69ab71d56545de06fcb2c9562e52659497551d/glyph/mj_plusx_v1_20/src/tofurengo_data/mj_plusx/v1_20/data_mj_plusx_v1_20.py). Save the inputs under the names below. Run from the repository root with a fresh output path.

```sh
python tools/audit_japanese_admin.py MJ.xlsx DWPI.py DWPIex.py targets.tsv > summary.tsv
```

The [audit script](../../tools/audit_japanese_admin.py) verifies all three SHA-256 digests, reads the vendor tables as data and produces a local inventory plus a summary. The inventory retains zero-padded IDs, all alternate sequences, both PUA profiles and review flags. Keep identifiers as text when importing into a spreadsheet. The summary reports distinct scalar and sequence hits separately. Review missing inputs and changes to source revisions before updating the target.
