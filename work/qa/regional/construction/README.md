# Regional component construction

[Build workflow](../../../../.github/workflows/context-studies.yml) · [Per-edition measurements](results.tsv) · [Drawing code](../../../local-forms/compose.py)

This is a separate builder for proposed additions. It compiles actual multipart variable TrueType fonts for the five Noto regional defaults in Sans, Sans Mono and Serif. It leaves the reproducible v0.108 and v0.109 builders and releases intact. The five Context-Study artifacts in the [build run](https://github.com/c933103/cjkfont1/actions/runs/49073732550) contain the compiled studies, donor recipes and hidden-character comparisons. Treat them as working drawings. They still need independent character and regional review.

## What changed in drawing

1. **Extract whole contour groups.** A straight gap between bounding boxes excludes many legitimate examples. [The segmenter](../../../local-forms/segments.py) groups nested contours, tries boundaries between projected contour centres and ranks them by overhang, separation and position. It rasterizes the two groups separately and rejects overlapping ink. A stroke can now project beneath another component. The inferred division can still be wrong, especially for a detached dot.
2. **Choose sources in the destination face.** Both host and corroborating example must have the same component on the same side with different neighbours. Require four distinct source characters and glyph IDs in the selected regional style. Score candidates by surrounding geometry, repeated stroke structure and evidence that language selection changes the host. Language sensitivity of the whole host is an imperfect indicator for a particular stroke. Other languages supply no contours.
3. **Fit the pair jointly.** Estimate separation from the two original neighbours. Try equal and opposite translations on the composition axis in five-unit steps, from 10 units inward to 15 outward per side on a 1,000-unit em. Both variable masters get the same translation. This keeps the original outlines, proportions and weight changes intact. It cannot harmonize an already mismatched pair of stroke weights.
4. **Check the available space while building.** Test the rendered components with a one-pixel exclusion margin at 200 ppem across the named weights and both axis endpoints. Reuse these masks across targets. Try the next pair when a fit fails. This is a sampled collision check. It cannot prove clearance at every interpolation point.
5. **Record the decision.** Each recipe identifies both source characters, both witnesses, their glyph IDs and contour indices, the ordered structure and the signed translation. For a positive shift the components move apart. Each compiled part is reopened to compare its character map and both endpoint outlines with the in-memory construction.

The search considers at most 48 representatives per slot and tries the 16 best combinations. This limits work on very common components. A missing result means that this search did not find a fit. The prior straight-gap method remains available for its own candidates.

## Examples

The five Taiwan Sans examples below were development cases. In the first two, 艨 and 舥 provide the rising stroke of 舟. 狷 supplies the two angled strokes in 娟 and 捐. For 岻 the first attempt chose 眡 despite repeated local examples with a horizontal stroke. The scorer now gives a small penalty to a pair shared across all languages when at least four and two thirds of the available representatives show localized glyphs. It then selected 坻. This rule applies across the editions. The examples illustrate the treatment of specific strokes and were excluded from the separate 750-per-edition challenge.

![Earlier constructions alongside the new donors, resulting glyphs and hidden originals](examples.png)

U+26A17 combines 舟 with 攴. The proof below uses the compiled studies at weights 300, 400 and 700. Each group names its two regional source characters. The source descriptions alone cannot settle every regional detail of the result.

![U+26A17 drawn in the 15 regional editions at three weights](weights.png)

## Results

The scan examined 102,999 targets per edition. The contextual builder compiled **90,850 mappings for 10,941 distinct characters**. The straight-gap survey found 9,021 candidate mappings for 1,893 characters. The two sets overlap by 8,366 mappings. There are 82,484 mappings unique to this builder and 655 unique to the previous method. Neither count implies release eligibility.

| Edition | Previous candidates | Built here | Right-side 攴 | Top/bottom |
|---|---:|---:|---:|---:|
| Sans-HK | 662 | 5,889 | 41 | 485 |
| Sans-JP | 310 | 3,892 | 22 | 395 |
| Sans-KR | 551 | 5,206 | 43 | 496 |
| Sans-SC | 1,437 | 8,812 | 66 | 840 |
| Sans-TC | 1,134 | 7,677 | 59 | 743 |
| SansMono-HK | 712 | 6,469 | 42 | 501 |
| SansMono-JP | 338 | 4,419 | 30 | 407 |
| SansMono-KR | 576 | 5,815 | 43 | 518 |
| SansMono-SC | 1,523 | 9,590 | 72 | 871 |
| SansMono-TC | 1,215 | 8,306 | 60 | 761 |
| Serif-HK | 105 | 4,561 | 38 | 345 |
| Serif-JP | 71 | 3,220 | 29 | 333 |
| Serif-KR | 71 | 4,106 | 44 | 398 |
| Serif-SC | 177 | 6,853 | 59 | 609 |
| Serif-TC | 139 | 6,035 | 51 | 551 |
| TOTAL | 9,021 | 90,850 | 699 | 8,253 |

On the same 11,250 hidden mappings with distinct regional alternatives, the previous builder drew 1,209 and this one drew 7,420. The earlier whole-character screen passed 1,133 of the former (93.7%) and 6,704 of the latter (90.4%). The expanded set includes harder cases. Of the new screen passes, 1,178 favoured another native regional rendering on the differing pixels. This is a reason to inspect stroke choice and placement. It does not identify the cause.

The following comparison is restricted to the **1,146 identical edition and character pairs both methods drew**. It separates changes in construction from changes in the sample.

| Measure | Straight gap | Contextual |
|---|---:|---:|
| Whole-character screen passed | 1,090 | 1,103 |
| Screen passed, matching enclosure counts and local preference | 507 | 613 |
| Both sizes disagree on enclosure count | 60 | 42 |
| Another region preferred, across all paired reconstructions | 227 | 182 |

The measures overlap. The challenge uses the same deterministic sample as the [regional preflight](../README.md). It tests existing localized glyphs and cannot estimate the accuracy of missing Unicode characters. The constructor only sees their descriptions. The reference drawings are withheld from selection, including other mappings to the same glyph IDs.

## Reproduction

Use the dependencies and pinned inputs in the build workflow. The regional-review artifact from the [matching preflight](https://github.com/c933103/cjkfont1/actions/runs/49073732604) supplies the reports directory. Run from the repository root with fresh output directories. The two proof scripts use DejaVu Sans for captions.

```sh
for style in Sans SansMono Serif; do
  python work/local-forms/build_context.py "$style" inputs studies component-cache
done
d=work/qa/regional/construction
python "$d/report.py" studies reports results.tsv
python "$d/examples.py" inputs component-cache reports examples.png
python "$d/weights.py" studies weights.png
```

For a single face, add `--regions TC` or another regional code and specify `--mode build` to skip the hidden-character run. The standalone build defaults to the project's Han 18 range file. The workflow passes the range file for the configured major version. It reuses measured contour groups and recalculates the donor choices after exclusions.

The scope is two-part left/right or top/bottom forms with a unique primary description and matching secondary description. Candidates exclude the native cmap and the earlier target inventories. These counts do not cover arbitrary nested and enclosing layouts, dictionary and historical traditions, or other styles. Pixel design remains deferred.
