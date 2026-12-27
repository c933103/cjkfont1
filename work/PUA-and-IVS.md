# Private-use characters (PUA) and ideographic variation sequences (IVS)

The [coverage target](reports/unicode-targets.md) includes all 29,642 distinct registered IVS across six collections. The [exact pair inventory](reports/ivd-targets.tsv) groups base ranges by collection and selector. Check the [legacy text assessment](reports/legacy-text.md) before importing private characters. The counts below describe specific fonts and editions.

Choose a font by the text you need to preserve. A Han character count alone cannot tell you whether a particular name or historical spelling will display correctly.

| Text or requirement | Support | What to use |
| --- | --- | --- |
| Existing base + variation selector pairs | Available for specific pairs, with different inventories by region | Check the [Regular source counts](#regular-source-counts) and the exact face you use. The [expanded regional builds](noto-regions/README.md) include preservation checks. |
| Chinese proper name and book title marks | Adopted design; first implementation and local tests complete; production verification pending | See [new design](#chinese-name-and-title-marks--adopted-variation-sequence-design); Marks v1 is superseded. |
| Regional and library records | Initial mapping audit, glyph checks pending | Identify the encoding, edition and source ID before choosing a font. See [regional and library targets](reports/regional-ideographs.md). |
| Current municipal text · 行政事務標準文字 (MJ+) | Full set targeted, incomplete | Check the [administrative coverage report](reports/japanese-admin.md) for MJ, 変体仮名, GJ and non-kanji requirements. |
| Existing records · 住基ネット統一文字 and 戸籍統一文字 | Separate full compatibility targets, incomplete | Retain the source system, version and identifier. Check the legacy glyph independently of its modern correspondence. |

## Regular source counts

An IVS consists of an ideograph followed by a variation selector from VS17–VS256. Check the exact pair against the [Ideographic Variation Database](https://www.unicode.org/ivd/) for its registered collection and meaning. The [full Unicode inventory](reports/unicode-targets.md#full-unicode-target) includes standardized sequences using general variation selectors and Mongolian free variation selectors. Count VS15 text and VS16 emoji presentation separately. The table groups font entries by selector range. It counts distinct pairs, including those that explicitly select the default glyph. It does not certify complete coverage of any registry.

These are **per-face** measurements of the original [Sans and Sans Mono](../Sans/OTC/NotoSansCJK-Regular.ttc) and [Serif](../Serif/OTC/NotoSerifCJK-Regular.ttc) collections. The three Regular designs give the same counts for each regional default.

| Region | VS1–16 (U+FE00–FE0F) | VS17–256 (U+E0100–E01EF) | All pairs | Direct PUA mappings |
| --- | ---: | ---: | ---: | ---: |
| JP | 105 | 14,682 | 14,787 | 0 |
| KR | 286 | 36 | 322 | 0 |
| SC | 25 | 0 | 25 | 0 |
| TC | 18 | 0 | 18 | 0 |
| HK | 30 | 0 | 30 | 0 |

For example, in all three JP faces, 辻 with `U+8FBB U+E0100` selects an alternate glyph. `U+8FBB U+E0101` explicitly selects the default. A renderer that drops an unsupported selector can also show the default, so visual inspection alone cannot confirm support. Check the [OpenType cmap format 14 records](https://learn.microsoft.com/en-us/typography/opentype/spec/cmap#format-14-unicode-variation-sequences), then shape the pair and compare the selected glyph with the intended form.

The [HK Serif Regular build](regular/README.md) preserved all 30 original pairs and checked shaping under six language settings. For the expanded regional editions, the [OFF5 build](noto-regions/off5.py) checks the original variation glyph IDs. The [compatibility build](noto-regions/fonts.py) checks the retained pairs in each part. Keep a base and selector together in one face and part. Regional defaults, language substitution (`locl`) and historical JIS feature selection are separate from explicit IVS support. Check subsets, other weights, KX, Kai and Pixel independently before relying on a particular pair.

## Regional and library variants

[CCCII normalization and glyph checks](reports/roundtrips.md) demonstrate that successful byte recovery can coexist with a lost visual distinction. Standardized variation sequences help preserve some forms when both conversion directions and the chosen font support them.

For [TRON Code](reports/unicode-and-tron.md#tron-code), retain the implementation version, plane and code within the plane. Never map a whole plane to private use by arithmetic. The [registered sequence totals](reports/unicode-and-tron.md#registered-sequences) are versioned separately from the MJ workbook. The August 2026 IVD contains 11,392 Moji_Joho pairs.

Preserve the source code before conversion. For example, EACC positions `216324` and `456324` both convert to 齡. A Unicode-only record cannot tell a reader which position was used. A private code can also identify different records in two collections. Preserve a versioned source ID alongside the text and select an explicit compatibility font if needed. The [regional guide](reports/regional-ideographs.md) describes how to handle unmapped forms and conflicting codes.

Build [regional compatibility editions](reports/legacy-text.md#regional-release-targets) with their Unicode base included. The planned [JP and JP-N defaults](reports/future/release-matrix.md#japanese-defaults) preserve explicit IVS in both faces. JP-GJ uses JP, TW-CNS uses TC (Taiwan) and SC-GB uses SC. Preserve [standard text and variation sequences](reports/legacy-text.md#cns-and-unicode) across selections. Keep CBETA gaiji, Siddham and Rañjanā together. Give [EACC](reports/legacy-text.md#eacc) its own explicitly selected edition for current and historical PUA text. Keep each source ID for conversion and never infer a profile from a code point or the surrounding language.

For [overlapping private values](reports/future/collisions.tsv), preserve the source and edition per span. Keep conflicting mappings out of ordinary fonts. Do not automatically combine adjacent private characters or select a compatibility face through fallback. The [two-font experiment](reports/legacy-text.md#overlapping-private-values) shows how either choice can display an unintended character. Flag unknown input visibly in the application and retain the original.

## Japanese administrative characters

The primary target is **行政事務標準文字 (MJ+)**. It builds on **文字情報基盤 (MJ)**. A legacy record may map to a modern form that differs in detail. The project therefore also targets **住基ネット明朝互換** and **戸籍統一文字** in full. The [target list and audit](reports/japanese-admin.md) distinguish character access, exact glyph selection and migration between systems.

The [MJ文字情報一覧表 Ver.006.02](https://moji.or.jp/mojikiban/mjlist/) provides a useful check. Each original JP Regular face above maps **0 of 11,384** distinct Moji_Joho IVS pairs in column F and **89 of 89** SVS pairs in column G. Of the IVS pairs, 8,106 appear on rows with a 住基ネット code in column I. These results measure exact pair matches. A corresponding drawing might be accessible through another mapping.

For example, [MJ001588](https://moji.or.jp/mojikibansearch/info?MJ%E6%96%87%E5%AD%97%E5%9B%B3%E5%BD%A2%E5%90%8D=MJ001588) links 戸籍統一文字番号 `155960`, 住基ネット code `J+B290` and IVS `U+3AE0 U+E0100`. `J+B290` belongs to the 住基ネット code system. Ordinary Unicode `U+B290` remains the Hangul syllable 느. Converting the prefix alone would corrupt the name.

### Compatibility requirements

- Reconcile 住基ネット, 戸籍統一文字, MJ and the [Digital Agency’s administrative repertoire](https://www.digital.go.jp/policies/local_governments/character-specification) separately. Record the source version, checksum, stable glyph ID, input codes and expected form. Flag ambiguous matches.
- Support the documented Unicode characters, compatibility ideographs, SVS and registered IVS including Moji_Joho. Preserve existing Adobe-Japan1 selections. Test the glyph selected for each sequence, including default entries.
- Retain documented private mappings for each source, including the GJ provisional Plane 16 assignments in the applicable table. Preserve older documents when a standard encoding becomes available. Use explicitly named compatibility fonts or source-aware conversion for conflicting mappings. Keep the ordinary Unicode character map intact.
- Report direct characters, SVS, IVS, PUA, legacy codes and verified glyph shapes separately by face and version. A missing selector, fallback glyph or approximate regional substitute fails the exact-form check.

## Chinese name and title marks — adopted variation-sequence design

The active design replaces the eight experimental Marks v1 private-use scalars with **eleven project-specific variation sequences**. No PUA scalar is allocated for Chinese name or title marks in future main or compatibility editions. Existing unrelated legacy/profile PUA assignments are unaffected. Support the feature only in Hong Kong, Macau, Taiwan and mainland China editions (repository region IDs HK, MO, TC and SC respectively). Ship both a conventional default (existing behavior) and an interlinear default (proper-name and Type-A markings without selectors) for these editions only. Explicit selectors override either default. Other regional editions omit these private variation sequences and contextual feature.

| Base | VS1 (U+FE00) | VS2 (U+FE01) | VS3 (U+FE02) |
| --- | --- | --- | --- |
| U+FF3F ＿ | Proper name opening | Proper name closing | Literal fullwidth low line |
| U+300A 《 | Type A opening | Type B opening | — |
| U+300B 》 | Type A closing | Type B closing | — |
| U+3008 〈 | Type A secondary opening | Type B secondary opening | — |
| U+3009 〉 | Type A secondary closing | Type B secondary closing | — |

These are private, unregistered sequences of existing Unicode variation selectors, not standardized SVS or registered IVS. Before enabling them, check the exact eleven pairs against the pinned current UCD, draft targets and every target face's existing cmap format 14. Preserve existing standard and registered mappings; do not silently redefine a conflicting sequence. Unsupported renderers retain the base punctuation when ignoring the selector.

Examples (code point notation; intervening spaces are for readability only):
- `FF3F FE00 674E 767D FF3F FE01 FF3F FE00 675C 752B FF3F FE01`: two adjacent proper names 李白 and 杜甫.
- `300A FE00 53F2 8A18 300B FE00`: Type A for 史記.
- `300A FE01 53F2 8A18 300B FE01`: explicit Type B for 《史記》.

### Regional eligibility and two named default variants

Only HK (Hong Kong), MO (Macau), TC (Taiwan), and SC (mainland China) editions receive the feature and the two supporting releases. JP, JP-N, JP-GJ, KR, KX, SG/MY if separately offered, Vietnamese and other regional editions must neither include the eleven project-specific variation sequences nor change ordinary punctuation defaults. Eligibility follows the named edition, not shared outlines, script, inferred language or a mere change of language tag. TW-CNS and SC-GB may inherit the feature because they explicitly use the Taiwan and mainland China bases; other compatibility profiles may do so only if explicitly based on one of the four eligible editions.

Ship two separately named installable variants built from the same outlines, weights, regional and registered variation sequences, and eligible legacy profiles. The conventional default uses the existing ordinary font family name without a special suffix; only the new default receives the exact suffix `Name and Title Mark`. For example, `CJKFont1 Sans HK` and `CJKFont1 Sans HK Name and Title Mark`; substitute TC or SC and the appropriate style. Both support the same eleven explicit variation sequences. The suffix denotes activation by unselected punctuation delimiters, not automatic name recognition. Use distinct package filenames and family, full, typographic family and PostScript names, retaining existing conventional names and compact unique PostScript names for the suffixed variants. This remains an independent typography choice, not an additional legacy-encoding profile.

| Input without VS | Conventional (existing default) | Name and Title Mark (new default) |
| --- | --- | --- |
| U+FF3F paired around a name | Two literal fullwidth low lines | Proper-name delimiters; straight line below/left of the enclosed name |
| U+300A / U+300B, U+3008 / U+3009 | Type B brackets | Type A underlines (secondary level retained) |

In the Default variant, an unqualified U+FF3F alternates opening/closing within a proper-name span. An unmatched bare U+FF3F should be rendered literally, rather than causing an unbounded line or swallowing following text. In both variants VS1/VS2 have identical explicit meanings regardless of the default. Add U+FF3F VS3 (U+FE02) to force a literal fullwidth low line in either variant; this is needed to override the new default and is not a new scalar assignment. Explicit delimiters take priority over inferred delimiters. Do not activate a span for explicitly literal underscores. No Unicode or legacy profile differences between the two variants.

### Mandatory project-wide release scope

Eligibility is regional, **never a style allowlist**. Every current and future HK, MO, TC and SC face must ship both the conventional unsuffixed and `Name and Title Mark` defaults. This includes all styles (Sans, Serif, Sans Mono, Condensed, Kai, Maru Gothic, POP, handwriting, cursive, Kanteiryū, Kointai, clerical, seal or other historical designs wherever those regions exist), each static weight, variable axis range and instance, all regional and historical glyph selections on eligible bases, every pixel size (8, 10 and 12 px), regional subsets, eligible compatibility profiles, and every layout-capable distribution format (CFF, CFF2, TrueType, OFF5, OTF/TTF, TTC/OTC, WOFF2, Android and other packaging). A KX regional default remains excluded, but a style called KX is not disqualified if it also has an explicitly eligible regional edition.

The shared [release policy](reports/future/name-title-mark-release-policy.json) and [inventory gate](../tools/check_name_title_mark_release.py) require both verified variants for every eligible build instance, not only the first Sans/Serif preview. Enumerate instances from the authoritative full release inventory rather than a manually selected style list. The gate is an inventory/completeness check; actual layout, axes, strikes, registered sequences and output formats must pass their own verification. Unsupported implementations are open tasks, not exceptions. Partial previews must be explicitly labeled as partial.

Raw BDF and other formats incapable of carrying the shaping feature cannot themselves provide the two behaviors. They may remain supplemental exports only if the same design/strike also ships both verified layout-capable installable counterparts; do not count raw BDF as feature support.

### Span length

Prefer propagation without an intrinsic character-count limit within one shaping run. If a bounded implementation is necessary, support spans containing at least **8,192 enclosed characters** (counting Unicode text characters, excluding variation selectors and delimiters) and use 8,192 as the initial implementation cap, not a typographic requirement. Test 1, 2, 8,191, 8,192 and 8,193 enclosed characters for both mark types and both variants. If capped, leave an overlength pair visibly unmarked with its delimiters rather than silently marking an arbitrary prefix, where the shaping engine provides the needed context. Record actual behavior across independently shaped runs separately.

### Layout implementation and acceptance

Use non-default cmap format 14 entries for explicit delimiter glyphs. Propagate the straight or wavy mark state using contextual GSUB, suppress the Type-A/proper-name delimiter advances, and reuse line-segment glyphs through GSUB/GPOS where possible rather than duplicating character outlines. Initial, medial, final and isolated line segments are internal glyph design IDs, not encoded characters. Select horizontal or vertical segments through the ordinary vertical layout features. Join interior segments; separate adjacent spans at their shared boundary. Explicit Type B must retain visible brackets in both variants; explicit literal U+FF3F VS3 keeps a visible spacing underscore. Keep unselected brackets and underscores conventional in the Conventional variant and use the new defaults in the Default variant.

Test span lengths in both named defaults as specified above, one-character spans, adjacent names and titles, conventional nested title levels, mixed Type A/B, Han IVS/SVS, horizontal and vertical text, different widths, weights and region/style editions. Test line wrapping, tracking, copy/paste and fallback separately. Independently shaped runs cannot share font-only state; do not claim compatibility across such boundaries without evidence. The [first implementation and local tests](marks-v2/README.md) verify full-em spans on upstream Noto CJK samples. Production CJKFont1 candidate verification and non-full-em spans remain open. Treat this as an ordinary OpenType feature addition.

## CJKFont1 Marks v1 (retired prototype)

**Historical only.** The following eight values and encoder are retained to document the old experiment; they are not an active allocation, release requirement, or input convention for new documents. Do not add these PUA mappings to future fonts. Convert known v1 documents from retained delimited source or an explicitly identified v1 run; never rewrite unidentified private text.

The [experimental source, encoder and tests](https://github.com/c933103/cjkfont1/tree/806b9245e2828e16c6d4d8382d32e4e69dc42616/work/marks) define a private agreement for the two marks. These six static faces use the original Regular collections and retain their variation pairs. They do not inherit the expanded regional repertoire.

| Mark | Initial | Medial | Final | Isolated |
| --- | --- | --- | --- | --- |
| 專名號 · straight | U+103D68 | U+103D69 | U+103D6A | U+103D6B |
| 書名號甲式 · wavy | U+103D6C | U+103D6D | U+103D6E | U+103D6F |

Enter `[李白][杜甫]{史記}{漢書}` in the encoder for two adjacent names followed by two adjacent titles. Keep the delimited source for editing. The brackets and braces are input instructions. Each span starts over, so the two names stay visibly separate without inserting a space.

Use one zero-advance mark per full-em Han character. The order is **base → optional variation selector → mark**. Use isolated for one character, initial and final for two, and medial for every interior character of longer spans. For example, `{三國志}` encodes as `三 U+103D6C 國 U+103D6D 志 U+103D6E` with no spaces in the output.

The same codes draw below horizontal text and to the left of upright vertical text when the application applies `vert` or `vrt2`. Each outer end is inset 0.07 em by default, leaving 0.14 em between adjacent spans. Interior segments meet. Enable `ss01` only when the whole run shapes together to extend exposed ends while retaining the gaps.

[Unicode private-use characters](https://www.unicode.org/faq/private_use.html) have category `Co`. Zero advance does not give them combining or line-breaking behavior. Keep the base, optional selector and mark together. Check wrapping, fallback, copy and paste, and deletion in the target application. Tracking and distributed justification can break continuous lines.

### Collision and interchange policy

The old Marks v1 PUA allocation is retired, not relocated. Existing external mappings and reservations continue to take priority. No PUA block is reserved for the replacement design. Keep the historical prototype and its audit reproducible; do not ship its provisional mappings in new releases. Check the exact variation-sequence pairs for conflicts instead.

### Check proposed assignments (historical audit)

These commands reproduce the old PUA experiment only, not an active release gate.

The [audit](../tools/audit_mark_codes.py) found **66,358 distinct private values** across 16 pinned inputs, with no hits at `U+103D68–U+103D6F`. These include 4,823 in the BMP, 50,191 in Plane 15 and 11,344 in Plane 16. The 16 inputs cover both CNS editions, GJ, DWPI and DWPIex, both CBETA tables, EACC, HKIUG, CCCII and six Adobe UTF-32 CMaps. A previous candidate, `U+104B68–U+104B6F`, would conflict with CBETA `SD-AB6A` and `SD-AB6B`. [Private agreements](https://www.unicode.org/faq/private_use.html) can exist outside any published inventory.

Supply the five files used by the [collision check](reports/legacy-text.md#reproduce-the-checks). The first run caches additional inputs from the [regional](../tools/regional_sources.json) and [Marks](../tools/mark_sources.json) lists and verifies their Git blob IDs. Use `--offline` after populating the cache.

```sh
python tools/audit_mark_codes.py INPUT_DIRECTORY
python tools/audit_mark_codes.py INPUT_DIRECTORY --offline --font site.ttc --reserve 103D68..103D6F
```

The second example deliberately blocks v1. For historical audit reproduction, repeat `--font` for each unmodified base font and local gaiji font, and `--reserve` for each additional code or inclusive range in hex. Include documented reservations even if a font has no glyphs there yet. Use `--start HEX` to check a proposed replacement without changing any assignments. Recheck the full union when a source changes.

## Reproduce the counts

Run this Python snippet from the repository root with fontTools installed. The audited Git blob IDs are `a2033d0e4e53f568c3f418a7d5d8c951af3f76c1` for Sans and `e72653a3a41fc9a8930e0cb40af310c4472a753b` for Serif. The output columns follow the table above.

```python
from fontTools.ttLib import TTCollection

for style in ("Sans", "Serif"):
    path = f"{style}/OTC/Noto{style}CJK-Regular.ttc"
    for face in TTCollection(path, lazy=True):
        tables = face["cmap"].tables
        pairs = {(base, vs) for t in tables if t.format == 14
                 for vs, records in t.uvsDict.items() for base, _ in records}
        codes = {cp for t in tables if t.isUnicode() and t.format != 14
                 for cp in t.cmap}
        pua = {cp for cp in codes if 0xE000 <= cp <= 0xF8FF
               or 0xF0000 <= cp <= 0xFFFFD or 0x100000 <= cp <= 0x10FFFD}
        print(face["name"].getDebugName(1),
              sum(0xFE00 <= vs <= 0xFE0F for _, vs in pairs),
              sum(0xE0100 <= vs <= 0xE01EF for _, vs in pairs),
              len(pairs), len(pua))
```

For the MJ comparison, split each column F or G cell on `;`, parse each `base_selector` as two hexadecimal numbers and deduplicate within each column. Intersect each set with `pairs` for the JP face. For the 住基ネット subset, first restrict the rows to those carrying a `J+` code in column I. The measured workbook has SHA-256 `f79075bf006b66c5e57a6df60503c5a01679cabbcea2f124eb3758593cf6fd3f`.
