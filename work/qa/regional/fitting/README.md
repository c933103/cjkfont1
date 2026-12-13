# Fitting regional components into a shared em

[Study fonts and recipes](https://github.com/c933103/cjkfont1/actions/runs/49086427822) · [Fitting code](../../../nested-forms/fit.py) · [Clearance checks](../../../nested-forms/clearance.py) · [Per-edition counts](coverage.tsv)

The [previous builder](../nested/README.md) moved two components by equal amounts in opposite directions. It could run out of space at one edge even when the opposite side had room. This revision keeps every successful prior recipe and tries additional local placements for the rest. The study contains 110,617 mappings across 15 style-region combinations. Its union grew from 12,464 to 13,356 distinct code points. Neither number includes the original Noto cmap or prior local supplement targets. These are experimental additions. No release has been replaced.

| Region and chart results | Prior | Current | Added | With destination figure | Passed destination screen |
| --- | ---: | ---: | ---: | ---: | ---: |
| [JP](charts-JP.tsv) | 12,045 | 14,337 | 2,292 | 1,203 | 900 |
| [KR](charts-KR.tsv) | 15,750 | 18,361 | 2,611 | 194 | 126 |
| [SC](charts-SC.tsv) | 28,168 | 31,637 | 3,469 | 2,427 | 1,586 |
| [TC](charts-TC.tsv) | 23,777 | 27,022 | 3,245 | 1,957 | 1,314 |
| [HK](charts-HK.tsv) | 16,538 | 19,260 | 2,722 | 0 | 0 |
| Total | 96,278 | 110,617 | 14,339 | 5,781 | 3,926 |

The additions break down into 13,670 two-part forms with a unique primary description, 283 two-part forms with a destination-specific choice and 386 nested forms. The chart screen covers every addition. For 8,558 there was only a non-destination figure, including every HK addition. Of these, 6,061 passed the identity comparison. This supplies no evidence of the desired regional stroke treatment. No reference figure supplies outline points.

## Construction

1. Keep all previous source and witness restrictions. Search complementary positions in the same face. In addition to ten low-cost pairs, try up to ten with narrow combined dimensions. Increase the limit for neighbour-box differences from 65 to 90 units on the 1,000-unit em in this fallback. For nested forms, allow up to 25 units of outer movement per side and keep the original inner spacing search.
2. For ordinary pairs, measure each side's remaining margin at both variable endpoints. Allocate outward movement independently in five-unit steps, up to 35 units per component. Check neighbouring ink throughout the named weights and endpoints. In 7,025 cases a source pairing fit without moving any contours. Another 6,609 needed translations alone. Both appear under the reposition strategy in the recipes.
3. If necessary, find a common strip across both masters where there are no points and no curves or diagonals crossing it. Allow straight runs parallel to the movement axis only when at least 120 units long at both endpoints. Keep at least 25 units in the strip, remove at most one third of its width and cap removal at 30 units. Move the inner end toward the outer edge. The recipe records the strip centre and amount in font units. The vertical coordinate is measured down from y = 880. The search bounds and minimum lengths are experimental design choices.
4. Compile actual variable fonts. Rasterize each component separately from its contours in the output at 200 ppem. Test a one-pixel clearance at all named weights and the midpoint of each adjacent pair. Remove failing additions and recompile. The [build](../../../nested-forms/build.py) stores rejected recipes and affected weights in contact-rejections.tsv. Of 14,563 proposals, 224 failed. The survivors passed every sampled weight. The check applies to joins between components. It cannot prove clearance everywhere on a continuous axis or detect every internal stroke problem.

The [endpoint audit](edges.tsv) compares the compiled outline with the original source coordinates, independently of the placement search. In 705 drawings it found 756 shortened components. Of 79,766 consecutive point pairs including closing edges, 4,364 changed vector. Every changed edge was a straight axis-parallel run shortened by the recorded amount. All other vectors, including the control polygons of curves, were preserved. This establishes the geometric edits. Perceived weight and balance still need comparison to other characters of similar density.

## What happened to the 27 withheld drawings

The new search [recovered five](mouse.tsv). The image shows the four Sans Mono results, with the actual two source glyphs highlighted. The initial join places the same sources at their original coordinates. The third and fourth rows fit through translations alone.

![Glyph sources, overlapping joins and fitted variable glyphs at two weights](proof.png)

The [counter trace](counters.tsv) checks all five, including Sans U+2A56D. All five retained the three lower stems in both the source and witness for 鼠. All five still triggered the chart's enclosure warning. At 192 and 384 ppem in Regular, the selected 鼠 contours already enclosed three spaces. For every example both components retained their source counts, and the finished glyph had exactly their sum. This isolates a mismatch that existed before fitting. It does not settle whether the resulting form is appropriate. Leave the warnings visible. The other 22 remain unbuilt.

## Hidden originals

The samples and excluded glyph IDs are the same as in the earlier study. All previously successful controls reproduced the same recorded results. The last six columns describe only newly constructed controls. These are trials at Regular before the production clearance filter.

| Sample | Hidden | Prior built | Now built | Added | Passed ink and counter checks | Local preference | Other preference | Shared | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Regional choice](regional.tsv) | 3,750 | 1,902 | 2,107 | 205 | 165 | 74 | 34 | 48 | 49 |
| [Nested](nested.tsv) | 18,000 | 471 | 508 | 37 | 29 | 7 | 6 | 16 | 8 |

Among 242 newly reconstructed controls, 194 passed the ink and enclosure checks. Only nine used actual shortening. Of the 121 where the regional comparison expressed a preference, 40 favoured another region. These samples do not measure accuracy for the 13,670 additions with a unique primary description. A successful fit cannot establish regional correctness. Prioritize local same-position distinguishing strokes and a wider range of native placements for the still-sparse nested cases.

## Reproduction

Use the dependencies, pinned inputs and directory convention in the [earlier study](../nested/README.md). Unpack the [baseline](https://github.com/c933103/cjkfont1/actions/runs/49075680716) and [current](https://github.com/c933103/cjkfont1/actions/runs/49086427822) artifacts into separate directories, each containing all 15 edition directories. The chart comparison uses a local cache and the same source-label priority as the previous study. The proof uses DejaVu Sans for labels.

```sh
python work/nested-forms/test_nesting.py
python work/nested-forms/test_fit.py
d=work/qa/regional/fitting
python "$d/measure.py" baseline studies inputs charts.db results
python "$d/edges.py" studies results/edges.tsv
python "$d/trace.py" studies charts.db results
python "$d/proof.py" studies results/proof.png
```
