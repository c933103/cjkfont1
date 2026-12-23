# Name and Title Mark (VS design)

This is the first implementation of the adopted [eleven private variation sequences](../PUA-and-IVS.md#chinese-name-and-title-marks--adopted-variation-sequence-design). It does not encode the eight retired Marks v1 PUA scalars. Existing ordinary family names retain conventional punctuation and explicit VS support in HK/TC/SC; the new default uses the exact `Name and Title Mark` suffix. Other regional faces retain their original maps and layout.

## Running the preview build

The dedicated [Name and Title Mark workflow](../../.github/workflows/name-title-marks.yml) consumes the pinned 0.111 Unicode/Han TTC pair for every Sans/Serif weight. It produces candidates, not a replacement for the immutable 0.111 release. For local builds from a checkout:

```
python -m pip install -r work/unicode/requirements.txt
python work/marks-v2/build_collections.py CJKFont1/Unicode/0.111 Sans Regular out
```

Install both matched TTCs from either `conventional/` or `name-title-mark/`; the latter contains only HK, TC and SC editions. Existing PUA legacy profiles and other font styles will require corresponding source-build integration; no coverage claim is made for them. Source hash mismatches, occupied private variation sequences, glyph capacity overflow, missing expected delimiters or verification failures stop the build. CI also checks the published and draft standardized variant lists and sanitizes the TTCs before uploading candidates.

## Algorithm

The cmap format 14 entries distinguish explicit starts, ends, Type B brackets and literal underscores. There are 40 reusable added glyphs per participating face, not one copy for each Han. Sequential contextual GSUB inserts zero-advance, invisible state tokens after full-em characters. Reverse chained GSUB verifies a matching close before converting the tokens to visible initial/medial/final/isolated line shapes and suppressing the delimiters. Therefore a missing closer leaves visible ordinary punctuation, not an underline bleeding to the end of the run. There is no fixed length limit; the verification tests include 8,193 characters. GDEF filtering lets an enclosing title see through the zero-width marks of its nested lower level. Primary and secondary waves use separated baselines in this first implementation. The vertical features select the vertical drawings and restore literal punctuation orientation.

## Verification and current limits

- Local execution using a subset and a full-cmap subset of upstream Noto CJK HK Regular: 108 shape/metric checks across both variants on the full-cmap subset. Includes one/two characters, 8,191/8,192/8,193 characters, boundaries, nested titles, explicit overrides and both directions. The local upstream font is not the pinned CJKFont1 0.111 release. A 4-face collection fixture (HK/TC/SC/JP labels on upstream subset outlines) passed 324 checks with JP unchanged. The production collections must pass their own checks.
- The current implementation marks full-em cells, including the existing explicitly selected full-em IVS glyphs. It does not yet mark titles containing proportional-width characters, does not join spans across independent shaping runs (including multipart fallback), and has not yet passed desktop/mobile application interoperability or production release verification. A complete font-only span requires both delimiters in one shaping run. No fixed 8,192 cap is imposed.
- Preview verification samples existing IVS shaping and verifies all previous cmap pair records are preserved. It checks the supported regions and both named font variants separately. Old ordinary glyphs must retain IDs and unmodified regions must retain layout tables. Release publication remains gated on evidence; this workflow uploads build candidates rather than modifying a released font version.
