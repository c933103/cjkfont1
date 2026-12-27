# Future coverage beyond Unicode and regional forms

**Goal.** Be able to read the intended form and recover the original identifier in each supported source edition. Keep one source record for every distinction, even when several records use the same outline. The [project tracker](https://github.com/c933103/cjkfont1/issues/1) tracks delivery. These [targets](targets.tsv) are open work. No release gains coverage from an inventory entry.

## Making and storing glyphs

Keep [editable art](../../glyphs/README.md) under stable form IDs. Link it separately to [source records and proposed mappings](../../mappings/README.md). Only the release plan groups those records into editions. An unassigned drawing is valid work. Candidate links and generated font parts do not replace the source.

## Release targets

[Strict Sans Mono](widths.md#strict-sans-mono-release-goal) replaces the inherited placeholder within the same planned selections. Fit and drawing work is independent of coverage. An existing mapping can require new artwork. Plan the same regional, language and variation support as the corresponding text editions. [Ordinary text defaults](regional-spacing.md#ordinary-text-defaults) are specified separately for both writing directions.

The [regional plan](../legacy-text.md#regional-release-targets) groups the rows of [release-profiles.tsv](release-profiles.tsv) by `profile`. Target five named editions per applicable style. JP-GJ uses JP, TW-CNS uses TC and SC-GB uses SC. Provisionally use Taiwan (TC) separately for CBETA and [EACC](../legacy-text.md#eacc). Each has its own PUA mappings and both punctuation defaults. See the [style × edition plan](release-matrix.md). Keep EACC's 61 current and [235 historical](eacc-2004.tsv) private positions in the same dedicated EACC edition. The [project name and title marks](../../PUA-and-IVS.md#chinese-name-and-title-marks--adopted-variation-sequence-design) are planned as eleven private variation sequences with zero PUA allocations in the main release. Only HK, MO (Macau), TC (Taiwan) and SC (mainland China) main faces and explicitly based compatibility editions receive the feature. Ship ordinary unsuffixed family (conventional default) and `Name and Title Mark` (new default) named variants for those editions only; other regions omit the project-specific feature. The typography choice is independent of private profile selection. The [universal release policy](name-title-mark-release-policy.json) covers every current and future eligible style, weight/axis, design/strike, historical variant, compatibility profile, format and subset; preview coverage is not the final target. If needed, support an initial 8,192-character span cap.

## Order and scale

1. Complete the [standard repertoire](../unicode-targets.md) first. Include all Unicode 18 scripts and symbols across every plane, the separately identified Unicode 19 preview, standardized sequences, text and emoji presentation, every registered IVS and all applicable regional and historical forms. Route already encoded portions of every legacy collection here. Preserve explicit selector requests.
2. Resolve the remaining forms and support source-specific input across the [regional inventories](../regional-targets.tsv). Start with the published [Japanese administrative set](../japanese-admin.md), CNS, CBETA, the library tables and the named dictionary collections. Include whole forms missing from registered sequences, historical editions and distinctions merged by converters. Extend the samples to the complete documented sources.
3. Cover the grouped forms in Japan's family-register interchange system beyond MJ+, retaining individual source IDs and the official grouping.
4. Preserve the pre-grouping forms and any verified local differences among the entries accepted under MJ. Obtain original charts, fonts or facsimiles before drawing. Preserve a link to the original document when exact vendor appearance matters. Report missing reference material explicitly.

| Scope across collections | Approximate candidate checks | Assumption |
| --- | ---: | --- |
| Named sources with published GJ | 74,000–86,000 | Baseline comparison below |
| Include all grouped non-MJ family-register forms | 115,000–127,000 | Replace the first 9,175 GJ entries with about 50,000 groups |
| Retain all pre-grouping non-MJ records | 215,000–227,000 | Replace those 9,175 entries with about 150,000 records |

Each line includes the later 245 registration additions. Use one line at a time. The [Digital Agency diagram](https://www.digital.go.jp/policies/local_governments/character-specification) starts with about 1.63 million entries, or 700,000 after deduplication. About 550,000 could be identified with MJ and 150,000 could not. The former may still require distinct archival forms. The figures above exclude those possible extra distinctions.

**Capacity target.** Allow roughly 80,000–130,000 additional forms per major typeface and growth beyond 220,000 for archival work. Exercise builds, indexing, layout, fallback and packaging at **300,000 and 500,000 total glyphs per major typeface**, with room to grow. These are engineering scenarios, independent of the delivered glyph count. Preserve the [single-face and multipart editions](../../formats/README.md). Keep a base and its supported sequences accessible together. Share verified designs across regions where appropriate. Record style, weight, writing direction, historical tradition and pixel-size applicability separately. Resolve identity once before making style-specific drawings. Do not mechanically multiply each source count by the number of styles or regions.

## What to cover

| Source | Evidence and remaining target |
| --- | --- |
| Japan | All 9,420 [GJ IDs](gj.tsv), both cohorts, 住基ネット明朝互換, 戸籍統一文字, registration and immigration forms. Retain the [19 historical MJ IDs](mj-legacy.tsv). Keep differing old and new shapes addressable. |
| Library encodings | Compare original CCCII editions and layers against the 46,089-row converter and 3,773 further positions. Of the latter, 748 have a candidate scalar, 253 use a private F87F suffix and 2,772 are commented placeholders in the supplemental table. Confirm their status from charts. Check all EACC/MARC-8 and HKIUG positions, including 438 ambiguous EACC Han positions and 437 HKIUG positions across 446 rows. Include JAPAN/MARC substitutions and retain original bytes. |
| Taiwan and Buddhist texts | The [October 2026 CNS edition](https://data.cns11643.gov.tw/opendata/release.txt) has 19,073 Plane 15 rows. Check 18,567 whole-form candidates including household record 17-2171. Track the remaining 504 stroke/component records and two symbols separately. Reconcile 15,058 blank Unicode fields among 31,667 CBETA gaiji, SAT submissions, Siddham and Rañjanā. Count non-Han records separately. Target [one CBETA edition](../legacy-text.md#companion-fonts) for all three coordinated sets. |
| Dictionaries and TRON | Cover the actual [超漢字V](https://www.chokanji.com/ckv/manual/01-07-04.html) positions, including 78,675 GT and 51,053 大漢和辞典 entries. The 9,284 GT and 51,125 dictionary names in this comparison differ in scope. Preserve implementation, plane, position, volume, supplements and primes. Include 今昔文字鏡 by release, [T-Font](https://charcenter.tron.org/tfont/about.html) including about 35,000 宋明異体字 and bronze transcription forms. |
| Taiwan and historical dictionaries | Check the [Ministry of Education dictionary](https://dict.variants.moe.edu.tw/page.jsp?ID=9&powerMode=2) including all 106,303 entries. Track [Academia Sinica CDP 2.7](https://cdp.sinica.edu.tw/service/) including 91,510 regular and 74,143 historical forms. Preserve source script, date and component status. Avoid double counting links to CBETA and CNS. |
| Other regional and archival sources | Continue Big5, GCCS/HKSCS, MSCS/MSARG, GB, KS, KPS, JIS, Hán-Nôm, Sawndip, local extensions and vendor profiles. Review the [IRG working sets](https://www.unicode.org/irg/) against each later Unicode and IVD snapshot. Track prospective Taiwan, Korean, Vietnamese and SAT submissions separately from assigned characters. A new source reference can attach to an existing scalar. |

## Review records

The [per-source counts](screen.tsv) use the 13 December 2026 17:00 UTC [GlyphWiki](https://glyphwiki.org/) dump. IVD registration data are dated 3 August 2026. The screen compared named records with available scalar, regional and historical, IVS and SVS drawings in that order. It followed full-size unversioned aliases and compared exact terminal KAGE instruction strings. Differences in instructions may express the same character form. A mistaken alias can also conceal a difference. Review against original exemplars even for apparent matches.

| Sample | Source IDs | Distinct unmatched drawing records within sample |
| --- | ---: | ---: |
| [Japan](japan.tsv) | 151,878 | 22,083 |
| [Dictionary, GT and TRON](tron.tsv) | 61,036 | 20,705 |
| [Taiwan and Buddhist texts](taiwan-buddhist.tsv) | 17,326 | 9,598 |
| [Korea and Vietnam](korea-vietnam.tsv) | 21,684 | 3,330 |
| **Union after removing repeats** | **251,924** | **49,815** |

Of 251,924 IDs, 189,746 shared a comparison record, 36 were unresolved and 62,142 pointed to the 49,815 unmatched records. Each hash is the first 24 hex digits of a SHA-256 over the terminal instructions. Files partition the union by the first alphabetical GlyphWiki name in each row. Use all source names in a row to count a particular collection. A hash identifies a snapshot drawing, never a durable character identity.

- If the first phase already covers all MJ and generic variant drawings, the 11,767 rows marked `yes` are already represented. The residual is then 38,048.
- The [other checks](other.tsv) comprise 31,407 IDs without comparison data (2,706 GJ, 17,294 CNS, 11,407 CBETA), the 36 unresolved names, 3,773 supplemental CCCII positions and 875 EACC/HKIUG positions. One check per ID gives 36,091 additional checks. Adding this to the two residuals gives 74,139 or 85,906. Further overlap remains possible.
- The expanded sensitivity case includes the extra source groups marked `extended` in the screen. It counts 90,385 unmatched records, 65 unresolved names and 36,055 other checks. The resulting 126,505 checks describe a separate scenario. Never sum the scenarios or infer an exact missing-glyph count from them.

## Acceptance and reproduction

For each source and edition, retain original bytes or ID, original string, expected reference, exact standard or profile mapping, evidence and review status. Separate verified reuse, new design required, accepted substitution, ambiguity and missing evidence. Only a verified exact form can count toward exact coverage. Test round trips before and after normalization, fallback, vertical layout, copy and paste, and selection across font parts. A lossy search key must stay separate from archival input. Follow the [PUA policy and experiment](../legacy-text.md#overlapping-private-values).

Run `python tools/test_future_targets.py` from the repository root to check the committed queues, counts, GJ cohorts, registered pairs and collisions offline. [Source hashes](sources.tsv) identify the original input bytes. The GlyphWiki hash covers the extracted dump_newest_only.txt. The ecma35lib hash covers the master archive at the linked revision. Archive wrapper metadata may differ. Development URLs and live archives can change. When refreshing, retain the edition, diff IDs and reference shapes, and verify new decisions against the primary sources. These files contain identifiers and derived comparisons. Use the original sources for drawings. Unicode data © Unicode, Inc. See the [Unicode license](../UNICODE-LICENSE.txt).
