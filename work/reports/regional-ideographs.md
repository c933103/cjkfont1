# Regional and library ideographs

The project targets documented ideographs and required glyph variants in the [source inventories](regional-targets.tsv), including entries without a Unicode scalar or a registered variation sequence. Count a source position by **collection, edition and original identifier**. Track how it is encoded and whether its intended form renders as separate questions. The project’s Unicode Han total remains a separate measure.

This is an initial mapping audit. It adds no glyphs or private assignments. A source position can represent an alias, an obsolete mapping, a character, a component or a required glyph distinction. Confirm the source drawing before deciding that an extra drawing is needed.

See [Unicode and TRON Code](unicode-and-tron.md) for the other national standards, registered variants, GT書体 and dictionary indexes. The [Unicode 18 counts](unihan-counts.tsv) separate published references from codec measurements.

## Repertoires already represented in Unicode

Core Big5 Han, HKSCS and MSCS belong in the Unicode coverage and compatibility checks. They contribute **zero presumed unencoded characters**. Verify the exact edition, registered sequences and glyphs before declaring a font complete. Keep historical private codes only for documents that use those mappings.

| Inventory | Unicode representation | Font and conversion checks |
| --- | --- | --- |
| [Big5 core Han](https://www.cns11643.gov.tw/pageView.jsp?ID=9&la=1) | All 13,053 historical positions in the two Han ranges map in the tested codec. | All six original HK and TC Regular faces map the decoded values. Preserve the source bytes for duplicate positions. Treat vendor extensions and user-defined areas separately. |
| [HKSCS-2016 §3.2](https://www.ccli.gov.hk/doc/e_hkscs_2016.pdf) | All 5,033 entries have standard representations. The [2021 and 2025 additions](https://www.ccli.gov.hk/en/hkscs/what_is_hkscs.html) also have assigned values. | [HK Serif](../regular/README.md) covers the 5,033-entry snapshot and documents the additions and glyph change. Check other faces independently. Keep older GCCS and PUA input profiles separate. |
| [MSCS](https://www.unicode.org/irg/docs/n2938-MacaoSARActivityReport.pdf) | All 443 entries are covered by Unicode 15.0 or the Ideographic Variation Database. | [MSCS-2020 includes 79 variants](https://unicode.org/ivd/pri/pri418/). The [MSARG collection](https://www.unicode.org/ivd/msarg/) has 154 sequences including base forms. Test the exact pairs. The [original HK and TC Regular faces](../PUA-and-IVS.md#regular-source-counts) expose no VS17–256 pairs. |

The Big5 check below uses Python 3.12’s `big5` codec and fontTools from the repository root. It checks nominal access only. NFC merges `C94A` (U+FA0C) with `A461` (U+5140) and `DDFC` (U+FA0D) with `DCD1` (U+55C0). The resulting 13,051 distinct values cannot uniquely identify all source positions.

<details>
<summary>Reproduce the Big5 check</summary>

```python
from fontTools.ttLib import TTCollection
from unicodedata import normalize

positions = [n.to_bytes(2, "big") for lo, hi in ((0xA440, 0xC67E), (0xC940, 0xF9D5))
             for n in range(lo, hi + 1) if 0x40 <= n % 256 <= 0x7E or 0xA1 <= n % 256 <= 0xFE]
chars = [p.decode("big5") for p in positions]
assert len(positions) == len(set(chars)) == 13053
assert len({normalize("NFC", c) for c in chars}) == 13051
codes = set(map(ord, chars))
for style in ("Sans", "Serif"):
    with TTCollection(f"{style}/OTC/Noto{style}CJK-Regular.ttc", lazy=True) as fonts:
        for face in fonts:
            name = face["name"].getDebugName(1)
            if name.endswith((" HK", " TC")):
                assert codes <= face.getBestCmap().keys()
                print(name, len(codes))
```

</details>

## Library records

**Archival warning.** The [conversion and rendering tests](roundtrips.md) found 72 CCCII positions that lose their original bytes after NFC. The source table is only partially corroborated by independent references.

[CCCII](https://www.cns11643.gov.tw/pageView.jsp?ID=9&SN=&la=0&lang=tw) uses the arrangement of code positions to express relationships between forms. The [Library of Congress EACC tables](https://www.loc.gov/marc/specifications/specchareacc.html) include MARC-specific revisions and extensions. The [HKIUG table](https://doi.org/10.14711/dataset/0XCSAH) adds library-specific preferences and mappings. Preserve each table independently.

| Input | Observed mapping | Consequence |
| --- | --- | --- |
| Three bytes `21 33 5C` | EACC gives `U+5220` 删. The tested CCCII table gives `U+522A` 刪. HKIUG lists both and marks `U+5220` as preferred. | Identify the source before converting. Retain both alternatives and the mapping direction. |
| EACC `216324` and `456324` | Both map to `U+9F61` 齡. The former is labelled a variant of the latter. | Keep the original position even when the catalogue uses one search key. |
| `U+F0001` | CNS `19-2122` and CBETA `CB00001` share the value. | Require the collection ID. Do not infer identity from a shared number. |
| `U+10C973` | DWPI 4.10 `GJ007085` and CBETA Sanskrit `RJ-C973` share the value. | Keep DWPI and CBETA in separate [compatibility profiles](legacy-text.md#companion-fonts). |

### Measurements

The [snapshot results](regional-mappings.tsv) describe the [pinned mapping files](../../tools/regional_sources.json). These include mirrors and implementation tables. Verify them against the relevant official editions before release.

- Among 13,479 EACC rows labelled “East Asian ideograph”, 438 positions map to 214 shared Unicode values. The other 13,041 each have a unique value in this subset. All 61 private-use rows elsewhere in this EACC snapshot are components (35) or Hangul (26). Treat [historical PUA mappings](https://www.loc.gov/marc/specifications/specchar.chg9-04.html) and the [MARC 21 exchange rules](https://www.loc.gov/marc/specifications/speccharucs.html) separately.
- The two tested EACC and CCCII tables share 14,407 byte positions. They disagree on 106, including 95 labelled as ideographs in EACC. The tested CCCII converter covers 46,089 positions. It cannot establish exhaustive CCCII coverage.
- HKIUG has 22,785 rows for 22,776 source codes. Nine codes have multiple targets. A preferred reverse lookup cannot recover an original already discarded by conversion.
- The [CNS](https://www.cns11643.gov.tw/wordCount.jsp?ID=0) Unicode Plane 15 table has 20,644 values. Of those, 2,156 also occur in the CBETA gaiji PUA column. Unicode Plane 15 is independent of CNS plane numbering. The DWPI and CBETA Sanskrit columns share another 314 values. Overlap counts identify records for review. They cannot establish how many characters remain unencoded.

## Which forms belong in the font?

1. **Identify the source.** Save the original bytes or stable ID, edition, a reference glyph or facsimile, and evidence for the expected distinction. Check both directions of conversion. An identifier in a dictionary or archive need not be a text encoding.
2. **Check current assignments.** Compare each edition against [Unihan source references](https://www.unicode.org/reports/tr38/), standardized variation sequences and the [Ideographic Variation Database](https://www.unicode.org/ivd/). Search the original inventories as well. A Unicode-derived list alone omits candidates that never received a code. Recheck older PUA mappings after each Unicode update.
3. **Select the form.** Prefer documented Unicode characters and exact registered sequences. Use regional defaults or language features for genuine locale preferences. If two forms must coexist in the same language, retain explicit selection by source ID, a named companion face or a documented alternate glyph. Preserve compatibility characters and original sequences when normalization would lose information.
4. **Handle unresolved entries.** Keep unencoded drawings under stable source IDs. A composition description, search substitute or geta mark cannot pass exact rendering. Use a documented source PUA only with its matching profile. For a new private assignment require evidence, collision review, a versioned mapping and a migration path. Never silently combine conflicting profiles or assign a new IVS by convention.
5. **Verify each release.** Test each applicable style and weight in horizontal and vertical text. Compare against the source glyph, including after font fallback and multipart selection. Report exact forms, alternative access paths, aliases, substitutions, missing evidence and missing drawings separately. Round-trip original identifiers. A font cannot recover a lost byte sequence from plain text.

Regional checks include [historical Hong Kong assignments](https://www.ccli.gov.hk/doc/e_hkscs_1999.pdf), [Macao IVS](https://www.unicode.org/ivd/msarg/), [GB 18030 revision differences](https://www.unicode.org/L2/L2022/22274r-disruptive-changes.pdf), Korean and Vietnamese source inventories, [Japanese administrative text](japanese-admin.md) and [NDL cataloguing rules](https://www.ndl.go.jp/data/catstandards/characters). Keep [CBETA compositions](https://cbeta.org/character-composition-rules) and [SAT records](https://www.unicode.org/reports/tr45/) linked to their documentary evidence. Check non-ideographic records for collisions without adding them to the Han total.

## Reproduce the comparison

Run the [Python 3.12 audit](../../tools/audit_regional_mappings.py) from the repository root with a fresh output directory.

```sh
python tools/audit_regional_mappings.py build/regional
python tools/audit_regional_mappings.py build/regional --offline
```

The first run downloads missing files and verifies the Git blob IDs. Offline runs require the same cache. The script reads the mapping files as data. It compares EACC’s primary column, CCCII round-trip rows, all HKIUG rows, the CNS Plane 15 slice, CBETA PUA columns and active DWPI GJ values. It writes summary.tsv and review.tsv. The EACC ideograph row is a subset. The review file repeats its shared mappings under that narrower label. Use the original files for comments, preference flags and fallback values.

Before claiming coverage, reconcile the snapshots with the published editions and reference glyphs. For example, the Library of Congress overview states 15,738 mappings while the tested file has 15,739 rows including two space codes. Keep that discrepancy open until the editions are reconciled.
