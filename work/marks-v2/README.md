# Name and Title Mark (VS design)

This is the first implementation of the adopted [eleven private variation sequences](../PUA-and-IVS.md#chinese-name-and-title-marks--adopted-variation-sequence-design). It does not encode the eight retired Marks v1 PUA scalars. Existing ordinary family names retain conventional punctuation and explicit VS support in HK/TC/SC; the new default uses the exact `Name and Title Mark` suffix. Other regional faces retain their original maps and layout.

## Running the preview build

The dedicated [Name and Title Mark workflow](../../.github/workflows/name-title-marks.yml) consumes the pinned 0.111 Unicode/Han TTC pair for every Sans/Serif weight. It produces candidates, not a replacement for the immutable 0.111 release. For local builds from a checkout:

```
python -m pip install -r work/unicode/requirements.txt
python work/marks-v2/build_collections.py CJKFont1/Unicode/0.111 Sans Regular out
```

Install both matched TTCs from either `conventional/` or `name-title-mark/`; the latter contains only HK, TC and SC editions. The Sans/Serif preview is only the first implementation checkpoint. **Every current and future HK/TC/SC style and release instance requires both variants**, including variable CFF2/TrueType, OFF5, all weights and axes, all historical selections on those bases, all pixel strikes, subsets and eligible compatibility profiles. See the [mandatory release policy](../reports/future/name-title-mark-release-policy.json) and [scope inventory gate](../../tools/check_name_title_mark_release.py). Those other source-build integrations and layout verification remain open; they are not excluded. Raw BDF exports are supplemental and require matching layout-capable counterparts. Source hash mismatches, occupied private variation sequences, glyph capacity overflow, missing expected delimiters or verification failures stop the build. CI also checks the published and draft standardized variant lists and sanitizes the TTCs before uploading candidates.

## Algorithm

The cmap format 14 entries distinguish explicit starts, ends, Type B brackets and literal underscores. There are 40 reusable added glyphs per participating face, not one copy for each Han. Sequential contextual GSUB inserts zero-advance, invisible state tokens after full-em characters. Reverse chained GSUB verifies a matching close before converting the tokens to visible initial/medial/final/isolated line shapes and suppressing the delimiters. Therefore a missing closer leaves visible ordinary punctuation, not an underline bleeding to the end of the run. There is no fixed length limit; the verification tests include 8,193 characters. GDEF filtering lets an enclosing title see through the zero-width marks of its nested lower level. Primary and secondary waves use separated baselines in this first implementation. The vertical features select the vertical drawings and restore literal punctuation orientation.

## Verification and current limits

- Local execution using a subset and a full-cmap subset of upstream Noto CJK HK Regular: 108 shape/metric checks across both variants on the full-cmap subset. Includes one/two characters, 8,191/8,192/8,193 characters, boundaries, nested titles, explicit overrides and both directions. The local upstream font is not the pinned CJKFont1 0.111 release. A 4-face collection fixture (HK/TC/SC/JP labels on upstream subset outlines) passed 324 checks with JP unchanged. The production collections must pass their own checks.
- The current implementation marks full-em cells, including the existing explicitly selected full-em IVS glyphs. It does not yet mark titles containing proportional-width characters, does not join spans across independent shaping runs (including multipart fallback), and has not yet passed desktop/mobile application interoperability or production release verification. A complete font-only span requires both delimiters in one shaping run. No fixed 8,192 cap is imposed.
- Preview verification samples existing IVS shaping and verifies all previous cmap pair records are preserved. It checks the supported regions and both named font variants separately. Old ordinary glyphs must retain IDs and unmodified regions must retain layout tables. Release publication remains gated on evidence; this workflow uploads build candidates rather than modifying a released font version.

## Cross-run layout prototype

[layout_marks.py](layout_marks.py) runs in the application. It leaves the fonts,
the eleven private sequences and the existing build untouched. Installing the
preview alone still requires both delimiters in a single shaping run.

Call `layout([Run(text1, font1), Run(text2, font2), ...], region="HK", marked=False)`
with uharfbuzz fonts in logical order. Choose the **named base edition** for the
whole paragraph. Use `marked=True` for the Name and Title Mark default. Other
regions outside HK, TC and SC bypass the parser. Supply the correct fallback
face for each base character. A selector split off by a run boundary stays with
the base grapheme. Input offsets are Unicode code points, not UTF-16 units.

1. Pair complete spans across the paragraph before shaping. Hard breaks reset
   pairing. Empty and unmatched pairs remain visible. The parser permits one
   pending opener per kind and rejects crossing spans. An explicit name pair
   takes precedence over intervening bare underscores.
2. Keep the original string and source ranges. Omit only matched control
   graphemes from shaping. Isolate visible controls to avoid a second round of
   pairing in GSUB. Shape each font run independently, also splitting at changes
   in mark coverage. No synthetic delimiters enter the document.
3. Place HarfBuzz clusters using their actual advances. The sample breaker wraps
   between clusters. A host with its own line layout can call `decorate` on its
   final placements. Each span gets one fragment per occupied line, including
   the tracking between its clusters. Trim only the outer ends by up to 0.07 em.
   Draw straight lines for names and waves for titles below horizontal text or
   to the left of top-to-bottom text. See [the SVG renderer](demo_layout_marks.py).

### Reproduce

From the repository root, use the unpacked [Sans Regular preview from run
51344058815](https://github.com/c933103/cjkfont1/actions/runs/51344058815)
(artifact `CJKFont1-NTM-preview-Sans-Regular`), or use this directory's
`build_collections.py` with the pinned Sans Regular pair to regenerate it.
Set `PREVIEW` to the directory containing both variant subdirectories.

```sh
python -m pip install -r work/marks-v2/requirements-layout.txt
(cd "$PREVIEW" && sha256sum -c SHA256SUMS)
python work/marks-v2/test_layout_marks.py "$PREVIEW"
python work/marks-v2/demo_layout_marks.py "$PREVIEW" proof.svg
```

The [regression suite](test_layout_marks.py) reproduces the native failure and
checks the layout result. Measurements on the checksum-verified preview with
HarfBuzz 15.0.0 cover Sans Regular HK, TC and SC, both defaults, LTR and TTB.

| Explicit proper name | Native advance | Layout advance | Layout marks |
| --- | ---: | ---: | --- |
| 李白 in one run | 2 em | 2 em | One joined span |
| 李 and 白 shaped separately | 4 em | 2 em | One joined span |
| 李𠀀白 in Parts 1, 3 and 1 | 5 em | 3 em | One joined span |

Tests also cover both title levels, Type B, forced literals, split Han IVS/SVS,
adjacency, nesting, proportional advances, wrapping, tracking and excluded
regions. HK length tests cover 1, 2, 8,191, 8,192 and 8,193 enclosed characters
for all three mark kinds in both directions and defaults.

This is a same-size, single-direction prototype. The caller supplies run
boundaries and fonts. It does not implement bidi reordering, language-specific
line-breaking rules, optical collision avoidance or editor selection. Use
`Paragraph.source` for lossless source recovery. The SVG is a visual proof made
of paths. Desktop and mobile integration and other release instances remain open.
