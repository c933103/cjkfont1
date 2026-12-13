# Component design and per-glyph acceptance

Every assembled glyph gets geometry checks in its final coordinate system. Human review covers style-specific components in their positions, regional substitution rules, representative compositions and exceptions. Passing a component alone does not establish that it fits its neighbour.

The planning scope has eight modern styles with six regional or historical defaults, three archaic-looking styles with regional applicability still open, nine seal traditions/periods/forms, and separately designed 8, 10 and 12 px pixel fonts with size-dependent regional differences. At the Unicode 18 target of 102,999 Han, even one edition per archaic style and pixel size gives 6,488,937 character/edition combinations. Named weights, packaging formats and shared outlines have their own technical tests.

[Character identity checks](identity/README.md) test the source structure and identifying strokes in the exported glyphs. See the 8 px water-radical correction and the limits of the outline checks.

## Check every composition

- Compare each part with positional contours from the same regional design at the same weight. Measure effective stroke width (twice the filled area divided by contour perimeter), the balance between the two parts and local contour deformation. Matched control points help detect a damaged internal stroke even when the outer bounds and total ink are unchanged.
- Compare each part’s width, height and centre with its placement in the independently sourced reference boxes. Follow the native donor’s changes across weights. Measure the proportions and horizontal/vertical displacement of the pair, the gap, the relative ink centroids and actual ink intersection. An overhanging bounding box alone is acceptable.
- Run on every mapped composition, at its named weights and between neighbouring weights. Share calculations across regional defaults only after verifying identical output points, variation deltas, topology and donor glyph IDs for that recipe. The interval tests sample variable interpolation. They do not prove every real-valued axis location.
- The release check stops on open findings. Correct a common component, placement rule or variation master once and rerun all dependants. A legitimate optical exception needs a bounded style/context rule with reference examples and regression controls. A future rule adapter for an intentional join, cursive connection or enclosure needs its own reference behaviour.
- For pixel fonts, check the occupied cells, footprint, offsets, blank cells and component pattern against the authored design at that exact size. Test decoded output and lookalikes at each size. Human proofs enlarge the native grid without smoothing. A regional distinction may work at one size and need another treatment at a different size.
- Keep source attestation attached to a component, structural rule, edition and period. Use direct whole-character evidence where available. An inferred archaic or seal form remains labelled as a reconstruction. Uncertain regional applicability stays open.

## v0.103 audit

The audited growth masters contain 3,372 ordinary characters with 22,399 regional instances across Sans, Serif and Sans Mono. The separate review sample selects a stable example and the most contour-dense example from each populated style, region, structure, drawing method and regional-form category. It produces [171 distinct sample records](v0.103/review-sample.tsv) from 120 groups. Every instance still goes through the component-fit check.

| Family | Regional instances | Glyph × weight checks | Instances flagged at one or more weights |
|---|---:|---:|---:|
| Sans | 3,388 | 44,044 | 646 |
| Serif | 14,270 | 185,510 | 727 |
| Sans Mono | 4,741 | 14,223 | 582 |
| Total | 22,399 | 243,777 | 1,955 |

The findings affect 340 distinct code points. Intersection was detected for 36. The other findings are candidates for typographic correction or a more specific fitting rule. Results above measure the two-part growth-master recipes. Inherited Noto drawings, earlier HK Serif Regular overrides, Kai and historical reconstructions require the applicable source-specific checks. Each of the three released HK pixel sizes also passed a separate comparison of all 372 composites and 50 standalone drawings against its native grid.

[Sans findings](v0.103/Sans-exceptions.tsv) · [Serif findings](v0.103/Serif-exceptions.tsv) · [Sans Mono findings](v0.103/SansMono-exceptions.tsv) · [Pixel results](v0.103/pixel.json)

For U+22B08, the downloaded HK Sans variable TrueType part and the tested master have identical outline, deltas, axes and metrics. The intersection area is 0 at weights 100 and 900, 122.3 square design units at 300, 150.9 at 325 and 113.8 at 400. A test of the two master endpoints missed the collision.

![U+22B08 at three weights, with a magnified view of the collision](v0.103/U-22B08.svg)

The [native pixel measurements](v0.103/pixel-measurements.tsv) cover each composite on each grid. Each pair is compared with other designs sharing its left and right components at that same size. The [two spacing outliers](v0.103/pixel-context-findings.tsv) are U+5729 at 10 px (median gap across shared rows of 4.5 cells) and U+72DA at 12 px (1.5 cells). Each size has 48 pairs with fewer than five comparison glyphs on one side. Those remain unresolved in this peer comparison. The outlier threshold is three scaled median absolute deviations in both peer groups, with a floor of one cell or a 25% difference in effective weight. This tests the optical fit of the produced pair in addition to cell-for-cell fidelity.

**Reading the values.** Width, height, displacement, relative centres, optical balance, local outline and gap errors use 1/1000 em units. Effective-weight values are fractional deviations from the donors. Relative dimension values are changes in the first part’s share of the pair’s combined width or height. Intersection area is in squared design units. The first cutoffs are two reference pixels at 96 ppem for placement and gap, the larger of that distance and 10% for component dimensions, 5 percentage points for relative size, 12% for individual effective weight, 15% for pair-weight imbalance and 4 units for local deformation after a fit. Ink intersection above 1 square unit is flagged for these disjoint-component rules. These are starting tolerances for the modern two-part families. They require separate calibration for other styles and native pixel grids.

## Run and reproduce

The [QA workflow](../../.github/workflows/font-qa.yml) builds the regional masters, runs the fault-injection controls, checks every composition and uploads inventories, possible cross-character collisions and printable samples. [The publication workflow](../../.github/workflows/publish-noto-regions.yml) enforces the geometry check before packaging future editions made through that workflow. The durable tables above document the existing public release.

From a checkout with the Noto sources and the workflow dependencies, run the following commands for a local audit.

```sh
for style in Sans Serif SansMono; do
    python work/noto-regions/masters.py "$style" "sources/masters-$style"
    python tools/check_component_fit.py sources "$style" geometry
done
python tools/test_component_fit.py
python tools/review_regional_recipes.py sources review
```

Add `--enforce` to the geometry command to return failure on open findings. A donor or component change can be traced with `--changed-donor U+5FD1` or `--changed-component U+4E0B` on the review command. Pass an earlier `drawing-inventory.tsv` with `--previous` to identify additions, changed artwork/recipes and removed regional instances. The full current repertoire still gets automated checks. Samples are an inspection queue, never an approval count.

## Annual Unicode changes

The [versioned target generator](../reports/unicode-targets.md#reproduce-the-inventories) compares the Unicode 18 baseline with a separate 19 development snapshot and pins the IVD independently. Use its source and pair lists for the review queue, including chart changes on existing characters.

The workflow compares the pinned version with the latest final UCD monthly. The [delta tool](../../tools/unicode_target_delta.py) records input hashes, Han additions/removals, changes in related script/block/property repertoires, standardized variation sequences, and changes to Unihan IRG-source records. The [17.0.0 to 18.0.0 check](v0.103/unicode-17-to-18.json) added U+2B81E to this Han target (102,998 → 102,999). Changes in regional source evidence can require a new review of an existing code point. IVD registrations have a separate version history and are outside this UCD comparison.

Keep each released denominator pinned. On adopting a new version, regenerate targets per edition and exercise additions and changed dependencies. Retain prior evidence for unchanged drawings. New characters without a trustworthy decomposition, applicable regional rule or historical source remain explicit gaps. [Unicode versioned data](https://www.unicode.org/versions/) · [Unicode Character Database](https://www.unicode.org/reports/tr44/)
