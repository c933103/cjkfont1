# Unicode representation and TRON Code

Use the [target list](regional-targets.tsv) to identify each source. A collection can have complete Unicode text mappings and still require variant drawings. Count a new unencoded form only after checking the exact source glyph against current assignments, standardized and registered sequences, regional forms and aliases. Record a missing reference as unresolved until then.

## TRON Code

[TRON Code](https://www.chokanji.com/ckv/manual/01-07-01.html) assigns space to multiple repertoires. Support means preserving the source identity during conversion and selecting the intended form. A Unicode font alone cannot decode a TRON data stream.

| Repertoire | Coverage target |
| --- | --- |
| National standards carried in TRON | Route JIS, GB, KS and CNS positions to the corresponding edition and regional face. Keep the original plane and position for round trips even when Unicode unifies the characters. |
| GT書体 | The [超漢字V manual](https://www.chokanji.com/ckv/manual/01-07-04.html) lists 78,675 entries across planes 2–4. Obtain the matching GT tables and distinguish independent ideographs, variants, components and other entries. |
| 諸橋大漢和辞典 | The same manual lists 51,053 entries on plane 8 and plane 9 zone A. Preserve the dictionary edition, main or supplementary volume, entry number and prime marks. Compare the exact form with the Unicode references below. |
| Earlier and related sources | Keep [今昔文字鏡](https://ascii.jp/elem/000/000/305/305310/) records tied to the originating release. Track the [T-Font project](https://charcenter.tron.org/tfont/about.html) GT, 宋明異体字 and bronze-inscription transcription sets separately. The T-Font inventory does not establish a TRON plane assignment. |

**Preserve the profile.** The [B-right/V R4 implementation tables](https://www.chokanji.com/developer/doc/brightv.r4/diff/diff.html) describe GT assignments on planes 2–3 and a 51,110-entry dictionary allocation. The V manual above gives different figures. Never derive a missing-glyph total or a universal offset by combining releases. Reserved space and implemented characters need separate counts.

For example, the [documented text form](https://www.chokanji.com/ckv/manual/01-07-03.html) `&T23A162;` identifies plane 3, GT script 2, position `A162`. Save the original token, profile, plane and position before attempting a mapping. Require an exact round trip in the source profile. If unresolved, keep the token and reference drawing. Never assume the position is Unicode U+A162 or silently assign it to a shared PUA.

### Dictionary comparison

The [CJKVI index](https://kanji-database.sourceforge.net/dict/daikanwa/) contains 51,284 IDs. Unicode 18.0 [kMorohashi](https://www.unicode.org/reports/tr38/#kMorohashi) contains 50,883 distinct IDs after grouping selector alternatives. Of these, 5,354 have at least one selector-qualified reference.

- 50,882 IDs occur in both indexes. This establishes a candidate lookup by dictionary ID. It does not verify a TRON position or glyph.
- 402 CJKVI IDs lack an exact index match. **171 already have a UCS value** in the mapping field. Other records include missing numbers, editorial changes and cross-references. One ID, `44488'`, occurs only on the Unihan side. Keep prime marks significant.
- These indexes have different scope from the 超漢字V repertoire. The TRON-specific mapping and visual comparison remain open. No total for unencoded GT or 大漢和 forms is established.

## Other inventories

See the [byte, normalization and variant checks](roundtrips.md) for measured losses. Assigned Unicode values alone cannot certify round trips.

The [measured counts](unihan-counts.tsv) use Unicode 18.0 [Unihan properties](https://www.unicode.org/reports/tr38/), the [IRG source definitions](https://www.unicode.org/irg/prefixes.html), the earlier [regional audit](regional-ideographs.md) and the codec probes below. Counts are source positions or index references, never additional glyph totals.

| Source | Evidence and remaining scope |
| --- | --- |
| EACC, CCCII and HKIUG | All 13,479 EACC ideograph rows, 46,089 CCCII converter rows and 22,785 HKIUG rows have assigned Unicode outputs in the tested files. 13,254 EACC positions match kEACC exactly. Of 19,389 CCCII positions also in kCCCII, 23 differ in output. Keep all original positions. Neither identical output nor a converter subset proves exact coverage of the original charts. |
| JAPAN/MARC | Apply [NDL cataloguing rules](https://www.ndl.go.jp/data/catstandards/characters). A cataloguing substitution can lose the source form. Treat this as an interchange test, with no separate character count inferred from the format. |
| GB 2312, GB/T 12345, GBK and GB 18030 | kGB0 and kGB1 give 6,763 and 6,866 position references. The tested GBK codec maps 20,923 two-byte Han positions and GB 18030 maps 20,975. Preserve [edition-specific changes](https://www.unicode.org/L2/L2022/22274r-disruptive-changes.pdf) and older PUA uses. The codec check excludes four-byte sequences. |
| GB 7589 and GB 7590 | Verify the simplified charts separately. G3 and G5 refer to the **unsimplified** GB/T 13131 and 13132 counterparts. Their references cannot certify the original simplified inventories. |
| South Korea | K0 and K1 give 4,888 and 2,856 Hanja references for KS X 1001 and 1002. K2–K6 give 7,911, 1,834, 172, 404 and 599 for KS X 1027 parts 1–5. Check the exact edition, known gaps and compatibility ideographs, then verify KRName independently. |
| North Korea | KP0 and KP1 give 4,653 and 19,477 references for KPS 9566-97 and 10721-2000. Reconcile changed references using [Unicode Technical Note 50](https://www.unicode.org/notes/tn50/). These counts apply to Han references only. |
| Vietnam | V0–V4 give 2,345, 3,309, 3,198, 533 and 2,008 references for TCVN 5773, TCVN 6056, VHN 01, VHN 02 and Kho Chữ Hán Nôm Mã Hoá. Preserve [historical mapping differences](https://www.unicode.org/irg/docs/n2429r-VSourceChanges.pdf). Additional Nôm sources require separate inventories. |
| Japan | JIS standards and vendor extensions need position and edition checks. Python CP932 gives 7,076 two-byte Han positions with 6,716 distinct outputs. Preserve historical forms and vendor identity. [MJ+](japanese-admin.md) includes GJ private mappings that require independent review. |
| Taiwan and Hong Kong | See [Big5 and HKSCS](regional-ideographs.md#repertoires-already-represented-in-unicode). CP950 gives 13,072 two-byte Han positions with 13,070 outputs. ETen, Big5-2003 and local gaiji require their own profiles. [GCCS exclusions](https://www.ccli.gov.hk/doc/e_hkscs_1999.pdf) mean modern HKSCS coverage cannot certify all historical inputs. |
| CNS, dictionaries and archives | 1,531 of 20,644 entries in the dated CNS Unicode Plane 15 file share a plane and cell with Unicode 18 T-source references. Verify the drawing and edition before replacing a private code. Check 教育部異體字字典 and [Academia Sinica CDP](https://cdp.sinica.edu.tw/cdphanzi/) by ID and distinguish standalone characters from components. |
| Buddhist text | 15,058 of 31,667 CBETA gaiji rows have a blank unicode field. Check later assignments, compositions and source evidence. Unicode 18 has 3,714 SAT and one SATM reference. [SAT submissions](https://www.unicode.org/irg/docs/n2684r-SAT_2024_sub.pdf) also need a decision-by-decision check. Neither a blank field nor a proposal proves a new character. |

## Registered sequences

The [2026-08-03 IVD](https://www.unicode.org/ivd/) lists Adobe-Japan1 (14,684), Hanyo-Denshi (13,045), Moji_Joho (11,392), CAAPH (198), MSARG (154) and KRName (36). All registered pairs have a standard representation. A collection's entire glyph inventory may extend beyond its registered pairs. Test each exact pair and expected glyph. Collections can share pairs. The [eight new Moji_Joho registrations](https://www.unicode.org/ivd/pri/pri546/) explain why the current count differs from the older MJ workbook comparison.

## Reproduce the checks

Run from the project root with CPython 3.12. The [script](../../tools/audit_unihan_sources.py) verifies Git blob IDs against [Unihan and dictionary inputs](../../tools/unihan_sources.json) and the [existing regional inputs](../../tools/regional_sources.json). It writes aggregate counts and a local review list of unmatched dictionary IDs and candidate CNS positions.

```sh
python tools/audit_unihan_sources.py build/regional
python tools/audit_unihan_sources.py build/regional --offline
```

The Unicode source files are pinned to 18.0.0. CPython's built-in Unicode 15.0 database is used only to classify decoded values and check that library outputs were already assigned. The codec probe scans two-byte inputs and counts one-character results named CJK unified or compatibility ideographs. It does not audit all code lengths, font files or drawing correctness. For CNS, convert the decimal plane number to hexadecimal before matching the T-source prefix. For dictionary IDs, retain supplements and primes when grouping selector alternatives.
