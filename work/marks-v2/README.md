# Name and Title Mark (VS design)

This is the first implementation of the adopted [eleven private variation sequences](../PUA-and-IVS.md#chinese-name-and-title-marks--adopted-variation-sequence-design). It does not encode the eight retired Marks v1 PUA scalars. Existing ordinary family names retain conventional punctuation and explicit VS support in HK/TC/SC; the new default uses the exact `Name and Title Mark` suffix. Other regional faces retain their original maps and layout.

## Published previews

[Unicode 0.113](https://github.com/c933103/cjkfont1/releases/tag/v0.113-ntm-preview1) has 28 ZIPs. Each ZIP includes the two matching TTCs for a single weight and punctuation default. [Installation instructions](../../CJKFont1/Unicode/README.md) describe how to select the four parts. [Compact Sans Regular](https://github.com/c933103/cjkfont1/releases/tag/v0.111-compact-preview1) has one ZIP per region with independent OTF files.

The [0.113 verification run](https://github.com/c933103/cjkfont1/actions/runs/52117628769) checked all 112 style, weight and region combinations. The separate layout prototype passed 54 weight changes, 216 size and synthetic slant cases, 144 multipart render cases and 12 mixed cases. These tests cover the example renderer. Independent shaping runs in other applications require support from the application.

## Installable Compact fonts

[Compact Sans Regular](COMPACT.md) combines all nominal mappings from
Parts 1 and 2 of the 0.111 Sans Regular build in one OpenType face per
region, with both punctuation defaults for HK, TC and SC. The two extra test characters used in the
four-part example bring the count to 45,172. Each OTF works independently.
The [builder](build_compact.py) and [verifier](verify_compact.py) run at
build time only. Mark drawing happens inside the font.

This avoids a font switch for covered text. If an application splits a
span into separate shaping buffers, each buffer can still see only its
own delimiters. The optional application experiments below demonstrate
behaviour outside the font's control.

## Running the preview build

The [0.113 build workflow](../../.github/workflows/build-unicode-ntm-preview.yml) uses the pinned 0.113 base artifacts. The earlier [Name and Title Mark workflow](../../.github/workflows/name-title-marks.yml) consumes the pinned 0.111 Unicode/Han TTC pair for every Sans/Serif weight. It produces candidates, not a replacement for the immutable 0.111 release. For local builds from a checkout:

```
python -m pip install -r work/unicode/requirements.txt
python work/marks-v2/build_collections.py CJKFont1/Unicode/0.111 Sans Regular out
```

Install both matched TTCs from either `conventional/` or `name-title-mark/`; the latter contains only HK, TC and SC editions. The Sans/Serif preview is only the first implementation checkpoint. **Every current and future HK/TC/SC style and release instance requires both variants**, including variable CFF2/TrueType, OFF5, all weights and axes, all historical selections on those bases, all pixel strikes, subsets and eligible compatibility profiles. See the [mandatory release policy](../reports/future/name-title-mark-release-policy.json) and [scope inventory gate](../../tools/check_name_title_mark_release.py). Those other source-build integrations and layout verification remain open; they are not excluded. Raw BDF exports are supplemental and require matching layout-capable counterparts. Source hash mismatches, occupied private variation sequences, glyph capacity overflow, missing expected delimiters or verification failures stop the build. CI also checks the published and draft standardized variant lists and sanitizes the TTCs before uploading candidates.

## Algorithm

The cmap format 14 entries distinguish explicit starts, ends, Type B brackets and literal underscores. There are 40 reusable added glyphs per participating face, not one copy for each Han. Sequential contextual GSUB inserts zero-advance, invisible state tokens after full-em characters. Reverse chained GSUB verifies a matching close before converting the tokens to visible initial/medial/final/isolated line shapes and suppressing the delimiters. Therefore a missing closer leaves visible ordinary punctuation, not an underline bleeding to the end of the run. There is no fixed length limit; the verification tests include 8,193 characters. GDEF filtering lets an enclosing title see through the zero-width marks of its nested lower level. Primary and secondary waves use separated baselines in this first implementation. The vertical features select the vertical drawings and restore literal punctuation orientation.

## Verification and current limits

- Local execution using a subset and a full-cmap subset of upstream Noto CJK HK Regular: 108 shape/metric checks across both variants on the full-cmap subset. Includes one/two characters, 8,191/8,192/8,193 characters, boundaries, nested titles, explicit overrides and both directions. The local upstream font is not the pinned CJKFont1 0.111 release. A 4-face collection fixture (HK/TC/SC/JP labels on upstream subset outlines) passed 324 checks with JP unchanged. The production collections must pass their own checks.
- The font-only implementation marks full-em cells, including the existing explicitly selected full-em IVS glyphs. It does not yet mark titles containing proportional-width characters, does not join spans across independent shaping runs (including multipart fallback), and has not yet passed desktop/mobile application interoperability or production release verification. A complete font-only span requires both delimiters in one shaping run. No fixed 8,192 cap is imposed.
- Preview verification samples existing IVS shaping and verifies all previous cmap pair records are preserved. It checks the supported regions and both named font variants separately. Old ordinary glyphs must retain IDs and unmodified regions must retain layout tables. [Publication](../../.github/workflows/unicode-ntm-preview.yml) checks the complete set of weight packages and the separate application-level examples.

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
   between clusters. A host with its own line layout can call `decorate(placements, vertical=vertical)`
   on its final placements. Each span gets one fragment per occupied line, including
   the tracking between its clusters. Trim only the outer ends by up to 0.07 em.
   Draw straight lines for names and waves for titles below horizontal text or
   to the left of top-to-bottom text. See [the SVG renderer](marks_svg.py).

### Mixed weights, sizes and slant

Use one HarfBuzz font per style. Pass a positive `Run.size` ratio relative to
the paragraph size. The default is 1. This example assumes 16 px body text and
uses a 24 px bold middle character with a synthetic 12° slant.

```python
from math import radians, tan
import uharfbuzz as hb
from layout_marks import Run, layout

# regular and bold are the selected HK hb.Font objects.
middle = hb.Font(bold.face)
middle.synthetic_slant = tan(radians(12))
runs = [Run("＿\ufe00司", regular), Run("馬", middle, size=24/16), Run("遷＿\ufe01", regular)]
paragraph = layout(runs, region="HK")
```

Advances and glyph positions use paragraph em before line breaking. Paint each
outline at its run size. HarfBuzz applies the synthetic shear once. The layout
centres it around the Han cell. An actual italic font can be supplied directly,
though the preview tests use synthetic slant.

Each line fragment has a single `depth` below the baseline or left of the column
centre. The renderer uses a 0.032 em stroke and title waves with 0.032 em
amplitude and 0.5 em wavelength. These stay constant across the span. The
prototype reserves 0.06 em between the ink bounds and the nearest mark edge,
moving the entire fragment outward when necessary. Inner marks are positioned
first so enclosing marks can clear them as well. Wrapped fragments are measured
independently. The host remains responsible for space between lines or columns.

[Cross-run proof](proofs/cross-run.svg) · [Mixed weights](proofs/mixed-weight.svg) ·
[Size and slant](proofs/size-and-slant.svg)

### Reproduce

From the repository root, use the unpacked [Sans Regular preview from run
51344058815](https://github.com/c933103/cjkfont1/actions/runs/51344058815)
(artifact `CJKFont1-NTM-preview-Sans-Regular`), or use this directory's
`build_collections.py` with the pinned Sans Regular pair to regenerate it.
Set `PREVIEW` to the directory containing both variant subdirectories.
For the mixed-style checks also unpack `CJKFont1-NTM-preview-Sans-Bold` from
the same run to `BOLD`, or rebuild the corresponding Bold pair.

```sh
python -m pip install -r work/marks-v2/requirements-layout.txt
(cd "$PREVIEW" && sha256sum -c SHA256SUMS)
python work/marks-v2/test_layout_marks.py "$PREVIEW"
(cd "$BOLD" && sha256sum -c SHA256SUMS)
python work/marks-v2/test_mixed_styles.py "$PREVIEW" "$BOLD"
mkdir -p out
python work/marks-v2/demo_layout_marks.py "$PREVIEW" out/cross-run.svg
python work/marks-v2/demo_mixed_styles.py "$PREVIEW" "$BOLD" out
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

The [mixed-style tests](test_mixed_styles.py) cover 54 Regular → Bold → Regular
cases and 216 size and synthetic slant cases. They check glyph outlines,
advances, mark continuity, stroke width and clearance across the three regions,
both defaults and both directions. Additional checks combine nested titles,
a slanted Bold run, Part 3 fallback, tracking and wrapping.

This is a single-direction prototype. The low-level API accepts caller-supplied
runs. The preview adapter chooses the font parts for each style. It does not implement bidi reordering, language-specific
line-breaking rules, general glyph collision avoidance or editor selection. Use
`Paragraph.source` for lossless source recovery. The SVG is a visual proof made
of paths. Desktop and mobile integration and other release instances remain open.

## Optional application experiment

[render_marks.py](render_marks.py) is an offline command-line renderer for
the [Unicode 0.113](https://github.com/c933103/cjkfont1/releases/tag/v0.113-ntm-preview1) and [0.111](https://github.com/c933103/cjkfont1/releases/tag/v0.111-ntm-preview1) Name and Title Mark previews. Keep each version in a separate directory.
It selects Parts 1–4 automatically. It produces standalone SVGs that display
without the fonts installed. Applications that shape text without this layout
step still have the single-run limitation.

Run these commands in `work/marks-v2` with Python 3.12. Place
[CJKFont1-0.113-Sans-Regular-name-title-mark.zip](https://github.com/c933103/cjkfont1/releases/download/v0.113-ntm-preview1/CJKFont1-0.113-Sans-Regular-name-title-mark.zip)
in a directory called `fonts`. The ZIP may also be extracted there.

```sh
python -m pip install -r requirements-layout.txt
python render_marks.py --fonts fonts --region HK --marked --text "＿司馬遷＿《史記》" -o example.svg
```

- Use `--region HK`, `TC` or `SC` to select one named edition for the document.
  The `--marked` switch activates bare delimiters. Without it the renderer uses
  the matching `-conventional.zip` and only explicit selectors activate marks.
- Use `--input text.txt` for UTF-8 text, or pipe UTF-8 into stdin. For a change
  of style inside a span, use `--runs mixed-runs.json`. All three inputs retain
  the original characters. The program makes no network requests.
- Use `--vertical` for top-to-bottom columns ordered right to left. The inline
  limit `--width` and inter-cluster `--tracking` are measured in base em.
  `--em` sets the base size in pixels. Hard breaks reset pairing. Soft wraps
  preserve it and split the painted line at each wrap.
- The ZIP reader verifies embedded TTC checksums and uses temporary storage.
  For repeated work, extract the matching ZIPs once into the same directory.
  Keep each original TTC filename. Extracted collections are read directly.
  The renderer also accepts Actions builds unpacked into
  `fonts/Sans-Regular/{conventional,name-title-mark}` and corresponding style directories.

### Mixed styles

The [sample input](mixed-runs.json) uses Sans and Serif in Regular and Bold.
Put all four `-name-title-mark.zip` packages in `fonts` for this example. Each
object supplies `text` plus optional `family`, `weight`, `size` (a ratio to the
base size) and `slant` (degrees of synthetic slant). Omitted fields take
Sans, Regular, 1 and 0 independently for each object.

```sh
python render_marks.py --fonts fonts --region HK --marked --runs mixed-runs.json --em 54 -o horizontal.svg
python render_marks.py --fonts fonts --region HK --marked --runs mixed-runs.json --em 54 --vertical -o vertical.svg
```

[Horizontal output](proofs/auto-horizontal.svg) · [Vertical output](proofs/auto-vertical.svg)

The last name in this test deliberately uses the sequence of font parts
1 → 2 → 3 → 4 → 1. The entire grapheme follows the style of its base, even
when a selector comes from the next input object. Missing coverage, including
an unsupported selector pair, raises an error with the source code point offset.
The CLI stops before opening the destination if layout fails.

The SVG contains paths, a title with the source text and JSON metadata with
the original style objects and rendering settings. It preserves hidden
delimiters and selectors, so the source remains recoverable when sharing
the SVG. It does not provide editable text or a cursor. Each painted glyph
and mark has a half-open `data-range` in source code points.

### Application entry point

```python
from font_parts import Preview, Style
from render_marks import render

preview = Preview("fonts", "HK", marked=True)
styles = [Style("＿司"), Style("馬", family="Serif", weight="Bold", size=1.5, slant=12),
          Style("遷＿")]
svg = render(preview, styles, vertical=True, width=12)
```

Reuse the preview object for successive documents to share font data.
Use `preview.runs(styles)` to obtain HarfBuzz runs for the lower-level layout
API. The host can use the resulting cluster positions and fragments in its
own renderer.

The [end-to-end suite](test_render_marks.py) takes a directory with both
default variants of all four builds, eight packages in total. Run
`python test_render_marks.py fonts`. It covers 144 multipart cases across the
three regions, both directions, both defaults, two families, two weights
and three mark types, plus 12 mixed cases and error checks. Verification used
the checksum-verified collections from run 51344058815, both extracted and
repacked locally in the release ZIP structure.
