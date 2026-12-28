# CJKFont1 release matrix

Choose a [style and weight](#weights-by-style), an [edition and punctuation default](#outline-styles--editions), then a [font format](#font-file-formats). The [release method](#release-method) explains what goes into each download. One edition can span several files, and one collection can contain many faces.

[Current downloads](../../../CJKFont1/Unicode/README.md) · [Historical seal faces](#seal-script--historical-defaults) · [Pixel sizes](#pixel-designs--formats) · [JP and JP-N](#japanese-defaults) · [Regional decisions](#regional-release-decisions)

## Published Unicode 0.113 preview 2

[Unicode 0.113 preview 2](https://github.com/c933103/cjkfont1/releases/tag/v0.113-ntm-preview2) ships Sans and Serif at seven weights each. Sans Regular and Bold include Sans Mono. Each style and weight has seven regional faces and four additional Name and Title Mark defaults. The 28 ZIPs cover 176 selections. This preview has one JP selection. The [JP and JP-N split](#japanese-defaults) is planned for a future release.

Choose MO in either package for Macau. Both editions support all eleven explicit mark sequences. Both preserve Macau glyph defaults and registered MSARG variants. Use SC for simplified Chinese in Singapore and Malaysia. Variable fonts, additional styles, historical selections, private profiles and pixel strikes have separate targets below.

## Full Unicode coverage

Target [every Unicode 18 script and symbol](../unicode-targets.md#full-unicode-target) in each complete edition across its distributed parts. Keep the Unicode 19 draft in a separate preview. Apply the same target to the planned styles, all weights, JP and JP-N, both punctuation defaults where applicable and each native pixel size. Regional subsets must state their narrower coverage. Private-use editions preserve the underlying standard repertoire.

The full target has **172,376 text scalars and 432 contextual characters**. Check all 1,437 standardized pairs, 742 text and emoji presentation pairs and 29,642 registered IVS separately. Verify complex scripts and emoji sequences in context. The [0.113 Regular text gaps](../full-unicode-0113-gaps.tsv) and [missing selector mappings](../full-unicode-0113-pairs.tsv) track outstanding work. The current four-part arrangement describes preview 2. Recheck part capacity and shaping dependencies as coverage grows.

### Script variants

The [language and glyph checks](../unicode-targets.md#language-and-glyph-variants) cover Greek, Cyrillic and other scripts in every edition. A regional Han default must allow each run to select its own language. Include localized and stylistic forms, combining sequences and separately encoded alternatives alongside selector mappings.

## Width choices

**One Sans Mono family.** The inherited Mono serves as a placeholder in previews. The [redesigned 1:2 grid](widths.md#strict-sans-mono-release-goal) will replace it under the same Sans Mono identity after the [release checks](widths.md#release-checks). Refit or redraw existing characters and design missing forms. One horizontal cell is 500 units. Han, fullwidth kana, composed Hangul syllables and fullwidth punctuation each take two cells. See [Korean coding fonts](korean-mono.md) for measured examples.

**Sans Mono Hangul.** Use the [Hangul spacing rule](widths.md#hangul-in-sans-mono) in every region, both punctuation defaults and the planned variable masters. Increase the 920-unit advance to 1,000 by adding 40 on each side of a shaped block. Retain the original strokes. Redraw individual forms only when a documented defect requires it. U+0020 stays at 500. The Unicode static build now applies this to Regular and Bold. Existing 0.113 downloads keep their original metrics.

Keep the same edition row, Regular 400, Bold 700 and variable 400–700 target. Cover every applicable private profile, both eligible mark defaults, localized forms and variants. Preserve published archives and document reflow on upgrade. Do not schedule a second inherited Mono line or add a family suffix for the grid.

**Ordinary text.** Follow the [regional defaults by direction](regional-spacing.md#ordinary-text-defaults) for Sans and Serif and carry the regional punctuation conventions to other text designs. Use proportional Western letters, full-em Han and nominally full-em kana. Offer proportional kana as an independent option across regions, off by default. Select horizontal and vertical spacing separately. There is no extra P family. The P marker below refers to the provisional Taiwan bases for CBETA and EACC.

## Weights by style

### Sans and Serif weight targets

Both mixed-width families target **12 static weights each** and a continuous `wght` range of **50–950** with the same 12 named instances. Regular 400 remains the default. Sans Mono keeps Regular 400 and Bold 700.

Each row is required for both families. **Preview** means a static cut is in 0.113 preview 2. **In range** means the earlier variable master covers the coordinate, but the static cut still needs building and checking. **Extend** means the coordinate falls outside that master's range.

| Weight | Sans | Serif |
| ---: | --- | --- |
| 50 | Extend | Extend |
| 100 | Preview | Extend |
| 200 | In range | Preview |
| 300 | Preview | Preview |
| 350 | Preview | In range |
| 400 | Preview | Preview |
| 500 | Preview | Preview |
| 600 | In range | Preview |
| 700 | Preview | Preview |
| 800 | In range | In range |
| 900 | Preview | Preview |
| 950 | Extend | Extend |

This adds **five static cuts per family**. Draw and check new endpoint masters at 50 and 950 for both families. Check Serif 100 against the new light end. Verify stroke continuity at the light end and open counters at the heavy end, including dense Han characters.

Apply every weight to the [applicable editions](#outline-styles--editions), including the separate private-use profiles and both punctuation defaults for eligible regions. With JP and JP-N selectable separately, Sans and Serif each target 12 weights × 12 defaults = **144 selections**. Sans Mono contributes 2 weights × 12 defaults = **24 selections** once, giving **312 primary static selections** across these three families. Replacing the placeholder adds **zero**. The Mono private profiles add 2 × 9 = 18 separate selections including eight provisional. The packaging estimate of 24 family and weight builds and 48 ZIPs assumes Mono remains bundled with Sans. Check part capacity and size after redrawing.

### Published outlines

The static names below match the [0.113 build inventory](../../../tools/preview_inventory.py). Numbers follow the project's [weight map](../../formats/variable.py). The last column describes the full variable masters used in [earlier releases](../../noto-regions/README.md). **Preview 2 ships static TTCs only.**

| Style | Static weights in 0.113 preview 2 | Defaults in preview 2 | Earlier variable `wght` range |
| --- | --- | ---: | --- |
| Sans | Thin 100, Light 300, DemiLight 350, Regular 400, Medium 500, Bold 700, Black 900 | 7 × 11 = 77 | 100–900 |
| Serif | ExtraLight 200, Light 300, Regular 400, Medium 500, SemiBold 600, Bold 700, Black 900 | 7 × 11 = 77 | 200–900 |
| Sans Mono | Regular 400, Bold 700 | 2 × 11 = 22 | 400–700 |

For example, **Serif SemiBold** has its own ZIP for each punctuation default. **Sans Mono Bold** is inside the corresponding Sans Bold ZIP. The [14 builds](../../unicode/coverage.tsv) give 16 style and weight combinations, 112 regional faces before adding the 64 marked defaults, and 176 selections in total. There are 28 ZIPs because each build ships two packages. Each ZIP contains a **Unicode TTC** with CFF outlines for Parts 1–2 and a **Han TTC** with TrueType outlines for Parts 3–4.

The [earlier variable builds](../../formats/README.md) cover their own repertoires. In particular, the original HK Serif additions have Regular artwork. Each static weight inherits the applicable edition row below. For a variable font, preserve those choices throughout the axis, including between named weights. Keep the same weight range in both punctuation defaults of a given distribution. The Android range below is a separate packaging choice.

### Other styles and designs

The [Kai studies](../../regular/README.md#regular-kai) and [pixel specimens](../../formats/grids/README.md) have Regular drawings. For styles without released artwork, the last column proposes what to compare before naming weights. **These trials do not add weights to the release count.** A reference weight may be visually heavy in a display design.

| Style | Documented weight status | Weight development and release |
| --- | --- | --- |
| Condensed | Weights and width undecided | Develop a separate narrow design. Check stroke spacing, counters in dense Han, punctuation and vertical text at the intended width. |
| Regular Kai | Regular study | Compare a heavier master with Regular at brush joins. Check interpolation before offering a variable family. |
| Maru Gothic | No named weights set | Compare light, regular and bold drawings for consistent round terminals and open counters. |
| POP | No named weights set | Test a reference display weight and a heavier cut for legibility in dense characters. |
| Ballpoint handwriting | No named weights set | Compare fine and broad pen strokes while preserving joins and pen lifts. |
| Cursive | No named weights set | Check stroke contrast and connected strokes against exemplars at each proposed weight. |
| Kanteiryū | No named weights set | Start with the characteristic heavy drawing. Check that a lighter cut preserves its proportions. |
| Kointai | No named weights set | Compare stroke thickness independently of the broken edges of the impression. |
| Clerical | No named weights set | Check horizontal flares and stroke contrast across lighter and heavier drawings. |
| Seal script | No named weights set | Assess stroke width within each of the nine historical faces. A change of tradition is a separate face. |
| Pixel 8 px | Regular 400 only | One drawing per glyph on the 8 × 8 grid, shared by the bitmap and outline exports. |
| Pixel 10 px | Regular 400 only | One drawing per glyph on the 10 × 10 grid, shared by the bitmap and outline exports. |
| Pixel 12 px | Regular 400 only | One drawing per glyph on the 12 × 12 grid, shared by the bitmap and outline exports. |

For multiweight outline styles, publish each static cut when its drawings are ready. Add a continuous `wght` axis when compatible masters and intermediate shapes pass review. Synthetic bold or slant in a layout test does not establish a released weight or italic face.

## Outline styles × editions

**C** means one conventional default. **C+M** means both the unsuffixed conventional family and the family suffixed `Name and Title Mark`. Both must support the same eleven explicit VS overrides. **P** indicates a provisional Taiwan base for both versions.

| Style | JP | JP-N | JP-GJ | KR | SC | SC-GB | TC | TW-CNS | CBETA | EACC | HK | MO | KX |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Sans | C | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C+M | C |
| Serif | C | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C+M | C |
| Sans Mono | C | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C+M | C |
| Condensed | C | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C+M | C |
| Regular Kai | C | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C+M | C |
| Maru Gothic | C | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C+M | C |
| POP | C | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C+M | C |
| Ballpoint handwriting | C | C | C | C | C+M | C+M | C+M | C+M | C+M (P) | C+M (P) | C+M | C+M | C |

The eight base editions give **12 defaults** per full modern row. HK, MO, SC and TC each have two. [JP and JP-N](#japanese-defaults), KR and KX each have one. The five PUA profiles add **9 defaults**, four provisional. That gives **17 firm + 4 provisional** per row. [Plan MO separately from HK](#macau-and-hong-kong). Use SC for [SG and MY](#singapore-and-malaysia) without additional editions.

**Condensed** is an additional modern outline style with its own named releases. It follows the full edition row above. The 12-weight plan applies only to Sans and Serif. Condensed will be counted in package totals once its weights are set.

The [scope tracker](https://github.com/c933103/cjkfont1/issues/1) now covers nine modern styles and three with region-specific applicability. Eight modern styles are listed above. One of Cursive, Kanteiryū, Kointai and Clerical will also use the full row. Which one remains undecided. The other three follow the same rules for each applicable region.

### Private-use mappings and punctuation

| Named PUA edition | Unicode base | Private inputs | Conventional | Name and Title Mark |
| --- | --- | ---: | --- | --- |
| JP-GJ | JP | 9,425 | Yes | No |
| SC-GB | SC | 106 | Yes | Yes |
| TW-CNS | TC | 25,498 | Yes | Yes |
| CBETA | TC provisionally | 33,907 | Yes | Yes |
| EACC | TC provisionally | 296 | Yes | Yes |

Use [profile source rows](release-profiles.tsv) and the [mapping rules](../legacy-text.md#regional-release-targets). TW-CNS, CBETA and EACC inherit Taiwan's ordinary forms independently. Never merge their PUA mappings. EACC includes 61 current and 235 retired assignments. CBETA includes gaiji, Siddham and Rañjanā. The mark feature consumes zero PUA positions.

Apply the [two-default rule](name-title-mark-release-policy.json) to every HK, MO, TC or SC instance, including new styles, eligible historical faces, subsets, variable axes, weights and all layout-capable [formats](../../formats/README.md). Other bases omit the private mark sequences. JP and JP-N both use conventional punctuation. JP-GJ remains a single, independently named private-use profile based on JP.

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

Each size has **one static weight, Regular (400)**, with no variable weight axis. The three sizes are independent designs. File formats and punctuation defaults share the same weight.

| Native design | Weight | BDF | Installable bitmap companion |
| --- | --- | --- | --- |
| 8 px | Regular 400 | 8 px strike | TrueType with 8 px EBDT/EBLC |
| 10 px | Regular 400 | 10 px strike | TrueType with 10 px EBDT/EBLC |
| 12 px | Regular 400 | 12 px strike | TrueType with 12 px EBDT/EBLC |

Defer expansion into regional pixel editions. Preserve the current HK work. Any HK, MO, TC or SC strike that ships requires both verified layout-capable defaults. A raw BDF alone cannot implement contextual marks.

## Font file formats

The [format guide](../../formats/README.md) describes existing exports. The table gives the targets for every applicable style and edition as artwork becomes available. A regional default chooses glyph forms. A regional subset also reduces character coverage.

| Distribution | Font files | What one download provides |
| --- | --- | --- |
| Full static baseline | 24-bit OFF5 `.ttf` | One complete face per style, weight and edition for engines with OFF5 support. |
| Static compatibility | CFF `.otf` | Separately named parts of the full language-specific face, or a smaller regional subset. |
| Static collections | OpenType collection `.ttc` | A per-weight OTC groups regions and parts. A Super OTC groups all available weights of the design. |
| Variable compatibility | CFF2 `.otf` and TrueType `.ttf` with `glyf` and `gvar` | Full language-specific parts and regional subsets in each outline encoding. Choose one encoding. |
| Variable collections | `.otf.ttc` and `.ttf.ttc` | Collect the variable parts and faces separately for each encoding. |
| Google Fonts-style files | Regional `[wght].ttf` | A regional variable TTF for proportional Sans or Serif. Catalog submission is separate. |
| Android | Variable TrueType `.ttc` and compressed collection `.woff2` | The existing Android subset covers 400–900 in Sans and Serif. Distribute the full 50–950 range separately. Preserve the narrower Mono range in its own variable files. |
| Native pixel | Monochrome `.bdf` and `.ttf` with EBDT/EBLC | Separate native drawings at 8, 10 and 12 px. Supply matching installable outlines, OFF5, CFF parts and collections from the same grids. |

For HK, MO, TC, SC and profiles based on them, provide conventional and Name and Title Mark versions of each layout-capable output, including subsets and variable fonts. Keep their family names distinct. Distribute each private-use profile under its own name and keep it out of automatic fallback. Pair any native BDF with both installable variants for the same eligible design and size. The [pixel regional assessment](#pixel-designs--formats) remains deferred.

### Which releases contain these formats?

| Release | Available packages |
| --- | --- |
| [0.113 preview 2](https://github.com/c933103/cjkfont1/releases/tag/v0.113-ntm-preview2) | Paired static TTCs with both punctuation choices for the eligible regions. Coverage and limitations are in the [build report](../../unicode/README.md). |
| [0.103](https://github.com/c933103/cjkfont1/releases/tag/v0.103) | Earlier JP, KR, SC, TC and HK Sans, Serif and Sans Mono releases with OFF5, compatibility parts, collections and variable files. See the [archive guide](../../noto-regions/README.md) for the proportional mobile packages. |
| [0.102](https://github.com/c933103/cjkfont1/releases/tag/v0.102) | Earlier HK Serif, KX, Kai studies and pixel specimens. The [format guide](../../formats/README.md) identifies the limited repertoires and weights. |

## Release method

**Current downloads.** On [GitHub Releases](https://github.com/c933103/cjkfont1/releases), select the version, family, weight and punctuation default. For 0.113 preview 2, use `CJKFont1-0.113-{Sans|Serif}-{weight}-{conventional|name-title-mark}.zip`. Select the region in the application.

**Macau example.** For Sans Bold with automatic marks, download [Sans Bold Name and Title Mark](https://github.com/c933103/cjkfont1/releases/download/v0.113-ntm-preview2/CJKFont1-0.113-Sans-Bold-name-title-mark.zip). Install both TTCs and choose `CJKFont1 Unicode Sans MO Name and Title Mark Part 1` through `Part 4` in order. Replace the pair together.

Older `.tar.xz` and `.ttc.xz` downloads require extraction before installation.

**How to publish a version**

1. **Define the contents.** Compare full editions with the [complete Unicode inventory](../full-unicode-18.0.0.tsv). Keep editable drawings, character mappings and release profiles separate. List each style, weight or axis, edition, punctuation default, subset, strike and format in the build plan. Identify previews and their omissions explicitly.
2. **Build and check.** Build from a recorded commit. Verify coverage, registered selectors, default glyphs, mark behavior, names and fallback order in the exported files. Check variable instances between named weights and compare native bitmap strikes with their grids. Reconcile the outputs with the [release policy](name-title-mark-release-policy.json).
3. **Preserve the fonts.** Store versioned font files, notices, coverage and checksums in the parent repository. The [Unicode base procedure](../../../CJKFont1/Unicode/README.md#publishing-a-verified-preview) and [0.111 directory](../../../CJKFont1/Unicode/0.111/) show how base collections are archived. For 0.113 preview 2, the [paired preview workflow](../../../.github/workflows/unicode-ntm-preview.yml) publishes its ZIPs as release assets. Temporary Actions artifacts alone do not fulfill the archive requirement.
4. **Publish and verify.** Attach installable packages, licenses, installation instructions, the plan, inventory and checksums to a versioned GitHub Release. Check uploaded files against local SHA-256 hashes before publishing. Use a new tag for revised files. Link the verified downloads and remaining limitations from the release page.

## Regional release decisions

| Region | Verified external evidence | Release decision |
| --- | --- | --- |
| JP and JP-N | [Japanese fontmakers distinguish the two defaults](#japanese-defaults) for the same text. | Ship JIS90 as JP and JIS2004 as JP-N. |
| MO compared with HK | HKSCS-2016 and MSCS-2020 show different base forms for at least U+237C2 and U+8534. | Include MO as a separate regional release in every full modern row. |
| SG compared with SC | The sole shared SG/G entry in the pinned Unicode draft has matching source forms. | Use SC. |
| MY compared with SC | Malaysia has no Unicode source column. The published samples below show no distinct Malaysian default. | Use SC. |

For a proposed difference, cite the same Unicode input, script/style, source edition and exact chart location on both sides. Separate explicit variants, character choice, stroke order, design details and plain-character defaults. Record missing evidence separately from verified matches. Test fonts against the results only after establishing the expected form.

### Japanese defaults

Release **JP** and **JP-N** as two separately selectable Japanese faces for every style that offers JP. Both use the same Unicode repertoire. Selecting the face changes the default drawing for plain text without requiring a variation selector, language tag or OpenType feature.

| Face | Default for plain text | Example for 辻 (U+8FBB) | Optional switch |
| --- | --- | --- | --- |
| JP | JIS90 | One dot on 辶 | `jp04` for JIS2004 |
| JP-N | JIS2004 (JIS X 0213:2004) | Two dots on 辶 | `jp90` for JIS90 |

The **N** suffix follows the naming convention documented by [SCREEN for Hiragino](https://hiragino.screen.co.jp/support/faq/117) and [Morisawa](https://www.morisawa.co.jp/culture/dictionary/1901). Audit all [168 revised example glyphs](https://www.morisawa.co.jp/culture/dictionary/1952), including 辻 and 葛. Record which drawings differ by style and which can be shared. Track the ten added characters separately from changes to existing defaults.

- **Packaging.** Give each face distinct family and PostScript names at every applicable weight, in variable builds, subsets and multipart exports. Keep all parts of the selected edition together. Collections may contain both faces. Use the same JP or JP-N label across all parts and file formats.
- **Verification.** Compare both defaults against the [Japan Patent Office list of changed positions](https://www.pcinfo.jpo.go.jp/site/3_support/3_attention/03_09.html) and the JIS references in horizontal and vertical text. Check explicit IVS in both faces and preserve the requested glyph when language or historical features change. Test `jp90` and `jp04` in both directions where supported. Keep JIS78, JIS83, JIS2000 and the 2012 revision as separate audit checkpoints without automatically adding four more releases.
- **Upgrade.** Audit the earlier JP default before migrating it. Record any changes for existing documents in the release notes. The JP label on older downloads alone does not establish JIS90 coverage.

### Macau and Hong Kong

**Release MO separately.** A reader selecting the Macau face must get the Macau form for plain text without adding a language tag or a variation selector. A shared HK default would give the wrong reference form for at least the two inputs below. Offering only an alternate through IVS would require changing the text.

Give MO its own family or selectable face for each applicable style, weight and format, including inside collections. Provide both conventional and `Name and Title Mark` defaults under the [mark policy](name-title-mark-release-policy.json). Both must retain the same Macau Han forms. It has no separate PUA profile. Preserve standard MSARG sequences in both HK and MO.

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
