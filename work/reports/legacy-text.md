# Preserving private-use and legacy text

Use the [standard coverage target](unicode-targets.md) first. A source position, a Unicode string and a reference drawing each answer a different question. A successful conversion can still lose a variant or select an incorrect regional glyph.

## What the mappings can recover

The [candidate audit](legacy-candidates.tsv) compares the [pinned tables](../../tools/regional_sources.json) with both target lists. Each count below describes the tested edition. It does not certify the entire standard.

| Input | Finding | Recommended treatment |
| --- | --- | --- |
| CCCII | 46,089 raw mappings fall inside the Unicode 18 target. NFC loses 72 byte round trips. The converter disagrees with some Unihan references. | Preserve original bytes, layer and table edition. For compatibility characters test the standardized sequence and the original glyph. Keep a separate normalized search key. |
| EACC and HKIUG | 442 EACC rows share outputs, including 438 ideograph positions. EACC also has 61 private rows. HKIUG has 446 rows with ambiguous input or shared output. | Decode under the specific library profile. Retain alternatives, local ID, original bytes and chosen mapping. Do not conflate EACC with CCCII. |
| CNS 11643 Plane 15 PUA file | 1,532 of 20,644 rows have matching draft T-source positions. The earlier stable cross-check found 1,531. The extra match is CNS 9-7C28, U+FFE80 to candidate U+2403D. | Compare dated charts before accepting any match. U+2403D already existed, so a new reference alone can change the assessment. The remaining 19,112 need other evidence. |
| CBETA | 16,609 of 31,667 gaiji rows supply a Unicode field in the stable target. 15,058 are blank. | Check the exact form against the source image, retain CB ID, and check later registrations. Keep normalized substitutes out of the archival text. Check the Sanskrit table separately for glyph accuracy within the same [CBETA profile](#companion-fonts). |
| Japanese administrative DWPI | 8,703 of 9,175 active GJ rows list a base candidate. The other 472 do not. | A substitute base cannot establish identity. Use the exact MJ or GJ ID, edition and exemplars, including legacy 住基ネット and 戸籍 forms. Check registered IVS and SVS before private fallback. |

The draft adds no new candidate scalar in this particular comparison. Some source references have changed. See the [byte tests](roundtrips.md), [regional inventories](regional-targets.tsv), [Japanese scope](japanese-admin.md) and [TRON assessment](unicode-and-tron.md). All counts describe evidence for prioritizing review. A blank field does not prove a character is unencoded.

## How to support the text

1. **Direct standard text.** Decode bytes with a versioned converter. Prefer the exact assigned scalar, standardized sequence or registered IVS where glyph evidence permits. Verify each destination, including combining sequences and compatibility forms. Test Big5, CP950, HKSCS, MSCS, GB, KS, KPS, Vietnamese and JIS editions and vendor extensions independently. Even when a whole repertoire has Unicode representations, duplicate encodings may still need provenance.
2. **Shared Unicode mapping.** If language, historical feature or named face selects the correct glyph, preserve that selection in rich text. Retain a source record for plain-text export whenever several originals share an output. A font cannot reconstruct which input was intended from a collapsed string.
3. **Existing PUA.** Read the document with its known profile. For unchanged text select one [companion font](#companion-fonts) for the compatible sets used together. For mixed sources bind profiles per span or convert with retained originals. Never infer the profile from a private scalar alone. The [project marks](../PUA-and-IVS.md#collision-and-interchange-policy) are planned for the main release. Reassign them first if a conflict arises.
4. **Unencoded or unresolved identity.** Preserve the edition, raw bytes or ID, original character string, reference image and mapping decision. For TRON also preserve the implementation and plane, for dictionaries retain volume, entry and primes. Use an identified glyph or image in archival rendering until a mapping is verified. Consider a new private assignment only if standard selection and source-specific import cannot express a verified distinction. Check all known profiles for collisions, document scope and migration, and leave ambiguous imports unresolved.

The earlier pinned audit found **2,470 distinct conflicting private values**. CNS15 and CBETA overlap at 2,156 values, including U+F0001 for CNS 19-2122 and CB00001. CBETA Sanskrit and DWPI overlap at 314, including U+10504D for SD-B04D and GJ001180. A single global cmap cannot implement both meanings. These comparisons cannot prove a private value is free in every circulated font. No new private codes are assigned here.

For each conversion test raw bytes → text → original bytes, then repeat after NFC and NFKC. Compare against the source glyph independently in both directions of writing. Record whether recovery works from text alone, needs the source record, or remains unverified. Preserve unmapped input and error locations. Report disagreement instead of choosing the first reverse mapping.

Run the [inventory commands](unicode-targets.md#reproduce-the-inventories) to generate `legacy-review.tsv` and `private-conflicts.tsv` locally. In the summary, private and ambiguous flags overlap other columns. The last four columns partition input rows by candidate scalar membership. The test uses the catalogue Unicode field for CBETA, a position match for CNS and the substitute base for DWPI. It does not search for a substitute for every unresolved record.

## Companion fonts

**Group complementary sets in a single selectable edition per applicable style.** A compatibility profile identifies the sets and their editions. One selection can cover an entire document, including changes of script. Switch profiles only where the document uses a different convention. Keep the individual source IDs for round trips.

Use the source specifications or documented joint usage to establish which sets belong together. Check the combined mappings, reserved positions and shaping rules at each update. A shared value needs verified agreement on meaning and required form. If these differ, offer separate profiles. An empty intersection alone gives no reason to merge unrelated sets.

### Regional release targets

Each named compatibility edition includes the matching regional Unicode repertoire, variation sequences and layout behavior alongside its private mappings. For example, a document using Japanese GJ needs one JP edition for its ordinary text and its GJ forms. Keep its source-specific forms independent of the language of nearby text. Share outlines and build inputs with the main regional fonts.

The [release plan](future/release-profiles.tsv) counts logical editions per applicable style. Weights, file formats and compatibility parts do not multiply the mapping profiles.

| Edition | Unicode base | Private values | Selection |
| --- | --- | ---: | --- |
| Japanese GJ including compatible DWPI positions | JP only | 9,420 | Named edition |
| CNS October 2026 | Taiwan (TC) only | 19,073 | Named edition |
| CNS March 2026 | Taiwan (TC) only | 20,644 | Named legacy edition |
| CBETA | Undecided, test TC first | 33,907 | One named edition |

### CNS and Unicode

**Both CNS profiles share one TC Unicode base.** Select the private mappings by edition. Keep the standard character, registered and standardized sequences, regional defaults and shaping unchanged. An old source position is evidence for an importer, never an instruction to replace a standard mapping.

The [March tables](https://github.com/yintzuyuan/CNS11643-OpenData/tree/27a0ea7451215a4b4e5bad0fa1640977630e4b00/Tables/MapingTables/Unicode) and [October tables](future/sources.tsv) associate [nine shared code points](future/cns-reassignments.tsv) with different CNS positions. Eight stay under Unicode control. Only `U+FFE80` is private. All 1,604 CNS positions that moved from private use to standard text have destinations in the [Unicode 18 target](unicode-targets.md). Count their standard coverage there, with separate checks for any legacy aliases.

| Input | March profile | October profile |
| --- | --- | --- |
| `U+2403D` | TC Unicode base | Same TC Unicode base |
| `U+FFE80` | CNS `9-7C28` | CNS `10-5952` |

[IRG N2972R, item 420](https://www.unicode.org/irg/docs/n2972r-TCAHorizontalExtension.pdf#page=1) identifies `9-7C28` as the match for the existing `U+2403D` glyph. The [Unicode 19 source addition](https://www.unicode.org/L2/L2026/26232.htm#189-C9) supplies reference evidence for an already encoded character. Keep draft data identified separately. If an identified March document used `U+2403D` for `10-5952`, an importer can preserve that record and explicitly select the verified form. Never infer that intent from plain Unicode text or from the chosen font.

To reproduce the comparison, place October's pinned `MapingTables.zip` in `INPUT_DIRECTORY` and run `python tools/audit_cns_editions.py INPUT_DIRECTORY`. The first run caches the four pinned March tables there. Add `--offline` to reuse them. This checks the source mappings and Unicode targets. Rendered fonts need independent verification.

### Main release

- **Name and title marks.** Include the eight [project marks](../PUA-and-IVS.md#collision-and-interchange-policy) directly in applicable main faces after verifying the common allocation and layout. Keep the mark, base and optional selector together. Test zero advances, adjacent spans and both writing directions. Carry the same validated marks into editions based on those faces.
- **EACC.** Include support in the main distribution through explicit EACC import. Preserve original MARC-8 positions. For previously converted PUA text require a declared EACC mapping. Resolve to a verified form or show an unresolved reference. Do not claim the 61 private values in the default Unicode cmap. Neither feature requires a separate family.

All 61 [EACC private values](https://www.loc.gov/marc/specifications/specchar.pua.html) overlap the pinned Adobe-CNS1 UniCNS-UTF32-H CMap. They represent 35 components and 26 Hangul entries in EACC. In Adobe-CNS1 each shares a CID with a non-private Han character. For example, `U+E8D0` denotes EACC component `212A21`, while Adobe-CNS1 uses CID 15553 for both that code and `U+28BE7` (𨯧). The [comparison](future/eacc-conflicts.tsv) documents conflicting meanings. Its last column must never be used to convert EACC to Unicode. Adobe-CNS1 and Taiwan's CNS 11643 Plane 15 table are separate sources.

### CBETA

Try Taiwan (TC) for surrounding Unicode text. [CBETA's older Word guide](https://www.cbeta-org-tw.cbeta.org/format/whelp6.htm) uses PMingLiU as the default. Its [supplemental font](https://cbeta.org/post/30218) covers missing characters and does not establish a regional base. Compare ordinary text with CBETA editions before committing to the base. Preserve CBETA's documented forms regardless of the chosen region.

[CBETA's combined database](https://github.com/cbeta-org/cbeta_gaiji/tree/7b5c279ab4f7cc40e7e9268fb6dadd0d3ed01802) defines coordinated private assignments in two files. Target **one CBETA edition** for the following sets.

| Set | Source ID | Assignment rule | Distinct values |
| --- | --- | --- | ---: |
| Gaiji | `CB` + decimal ID | `0xF0000` + ID | 31,667 |
| Siddham | `SD-` + hex ID | `0xFA000` + ID | 2,074 |
| Rañjanā | `RJ-` + hex ID | `0x100000` + ID | 166 |
| **Union** | | **0 internal collisions** | **33,907** |

Use only listed assignments. Test mixed CB, SD and RJ text without a font switch or private marker. These are input mappings. The drawing inventory and visual verification remain separate.

Keep CNS and Japanese GJ outside this profile. In the [pinned comparison](future/collisions.tsv), CNS shares 1,763 values with CB, while GJ shares 285 with SD and 31 with RJ. A reader can select CBETA once without deciding which table supplies each character.

## Overlapping private values

**Require an explicit profile for ambiguous text.** A span can inherit the document profile. For example, `U+F0001` can mean CBETA `CB00001` or CNS `19-2122`. An adjacent private character can be independent text. Neither value proves which source the writer intended.

- **Known source.** Preserve the original bytes or string and source ID. Use a verified exact Unicode character, SVS or registered IVS where possible. For unchanged legacy text, bind the matching compatibility face through explicit document metadata or user selection. Keep conflicting codes out of ordinary fonts and compatibility faces out of automatic fallback.
- **Missing or conflicting source, or unavailable face.** Preserve the input. The importer or viewer should show a visible diagnostic such as `[unresolved U+F0001]` outside the original text. A font cannot guarantee this warning once a different font handles the value.
- **Copy or export to an unaware application.** If exact display cannot be established, offer a visible reference such as `[CNS-20261028/19-2122]` or an unresolved diagnostic in a separate plain-text rendering. Never silently reparse literal brackets as a private encoding. For exact appearance supply a verified rendered copy with the original record.

The [updated comparison](future/collisions.tsv) uses four source tables and checks the eight Marks v1 codes separately. It finds 2,079 overlapping values. The October 2026 CNS table and CBETA share 1,763. The official August 2026 GJ font and CBETA Sanskrit share 316, including GJ009244 and SD-DA42 at U+107A42 and GJ009249 and SD-E2EA at U+1082EA. Marks v1 has no overlap in these tables. Preserve the earlier 2,470-value snapshot for older editions. These are conflicting assignments to check, even if two drawings later prove equivalent.

### Can a private selector distinguish two sources?

[Unicode 18 §3.6.2, D57a–D57g](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-3/) and [§23.4–5](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-23/) distinguish assigned variation sequences from private characters. A PUA code has no standard variation-selector behavior. A standard selector after a private base creates no assigned pair. Using an unassigned pair to switch meanings conflicts with Unicode conformance. [IVD registration](https://www.unicode.org/reports/tr37/) requires an eligible ideograph and a variant of that ideograph. It cannot resolve unrelated meanings of a reused code.

### Why private marker ligatures are excluded from release fonts

The [in-memory probe](../../tools/probe_private_markers.py) gives the same text to two synthetic fonts. One uses an OpenType [required ligature](https://learn.microsoft.com/en-us/typography/opentype/spec/features_pt#rlig) to combine a base and a private token. The other maps each token independently and assigns the first listed owner to each base. Both use boxes with a shared glyph order so the test can compare glyph IDs. No private tokens are allocated for release.

| Input | Marker font | Independent font |
| --- | --- | --- |
| Two literal private characters matching a rule | One source glyph, even without requesting a feature | Two ordinary glyphs |
| Token changed to the other valid source | Other source glyph without a warning | Two ordinary glyphs |
| Token with no rule for this base | Two separate glyphs | Two ordinary glyphs |
| Token lost | Unresolved base ID | First owner's glyph, even if the second was intended |

On HarfBuzz 15.0.0, all 4,158 test pairs combined by default in horizontal and vertical shaping. Every swap to the other valid token silently changed the selected ID. NFC and NFKC preserved the ambiguity. After token loss the second font chose a different owner for 2,079 assignments by construction. These counts describe the fixtures, not the frequency of errors in documents. The probe switches fonts directly and does not simulate an operating system's fallback order.

A deliberately unassigned `U+F0001 U+E0100` control selected a test glyph through [cmap format 14](https://learn.microsoft.com/en-us/typography/opentype/spec/cmap#format-14-unicode-variation-sequences). The other font ignored that selector and returned its own base mapping. A PUA value used in the selector field remained a separate glyph. Neither technique can tell whether the application or reader intended the protocol.

### Reproduce the checks

From the repository root run the following with Python, fontTools and uharfbuzz. The first command needs no data files beyond the repository. For the second, save the two [pinned inputs](future/sources.tsv) as `cbeta.csv` and `sanskrit.csv`. The last command also requires `gj.zip`, `ivd.txt` and `MapingTables.zip` to compare all sources against the committed collision list. Preserve old editions when source URLs change.

```sh
python tools/probe_private_markers.py
python tools/future_conflicts.py INPUT_DIRECTORY --cbeta-only
python tools/future_conflicts.py INPUT_DIRECTORY
```

Run `python tools/audit_eacc.py CACHE` to check the EACC comparison using the pinned [EACC table](../../tools/regional_sources.json) and [Adobe-CNS1 CMap](../../tools/mark_sources.json). Reuse the [Marks audit cache](../PUA-and-IVS.md#check-proposed-assignments) with `--offline` when available.
