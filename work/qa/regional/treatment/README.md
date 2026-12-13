# Regional component selection

[Comparison fonts and source records](https://github.com/c933103/cjkfont1/actions/runs/49088563430) · [Selected variable fonts](https://github.com/c933103/cjkfont1/actions/runs/49089189699) · [Selection table](selected.tsv) · [Code](../../../nested-forms/treatment.py)

The earlier ranking rewarded a source character when changing the language changed its glyph. The change could be entirely in the other component. The new builder measures the ink difference inside the required component in a particular position. It looks for the same treatment in other characters before changing the drawing. It keeps the other component, its placement and both weight masters' fitting parameters fixed.

These are experimental replacements for the [Fit Study](../fitting/README.md). The baseline remains available unchanged. The two-part comparison produced **5,480 alternative mappings**, of which **253** were selected for a smaller working font set. Neither set adds code points to the baseline. No nested, historical, KX, pixel or other new styles were included.

## What changed in actual drawings

![Before and after, including an adverse case in the final row](proof.png)

These six handpicked examples show five improvements and a regression. In TC 峬 the candidate uses the horizontal foot of 山 from U+5C9F. In KR 飥 the different treatment of the food component comes from U+9913. In HK 杪 the prior 木 fit the original better. The corresponding HK Sans family is flagged for conflicting evidence. The percentages measure agreement with the hidden local glyph only on pixels where it differs from a rival. They are sensitive to placement and do not give the probability that a character is correct.

## How the builder uses local examples

1. Select the destination face and keep the [existing source restrictions](../nested/README.md). Match the same host character shaped under another language setting, split it along the same axis and isolate the same slot. Reject incompatible boxes, negligible differences and low overlap. Comparison shapes supply measurements only. All points and witnesses come from the destination face.
2. For each region, style, axis, side, component and comparison language, compare normalized 48 × 48 ink masks. Use at least six distinct neighbours with distinct glyph IDs. At most 160 hosts per slot are sampled. Among the retained contrasting examples require a difference in the same direction in at least 60% and in reverse in at most 10%. Keep connected areas of at least five pixels and at least twelve pixels overall. These thresholds are experimental. This measures recurrence among differing forms and can miss a shared treatment.
3. If the prior donor scores below 60% against one comparison, try a same-slot local donor and witness. Require scores of at least 75% and 65% respectively against every available comparison, a gain of at least 25 points on the weakest comparison, and at least four supporting characters outside the old and new host sets. Search past collisions. Never change a part that was itself shortened. Rerender the compiled variable font at named weights and their midpoints. Drop and recompile on contact. The treatment recipe labels a newly paired unshortened form as reposition even when its recorded translations have not changed.
4. Retain the controls, source and witness IDs, contour indices, old and new scores, per-rule masks and supporting host lists in the workflow artifacts. The comparison script checks all unchanged donor and placement fields against the baseline.

## Paired test on hidden originals

Each edition used 250 targets with region-specific descriptions and 1,250 with unique descriptions and multiple language glyph IDs. Exclude all sampled characters and glyph aliases across the five languages from donors, witnesses and rule evidence. Use the same exclusions in both construction arms. These enriched samples differ from the earlier nested trial.

Of 22,500 edition-target pairs, 11,351 were reconstructable and 8,162 of those had a rule for at least one component. The builder changed 618 after rejecting three for insufficient clearance. The table covers only those 618 pairs. The remaining reconstructable controls kept their drawings.

| Region | Changed | Local before | Local after | Other before | Other after |
| --- | ---: | ---: | ---: | ---: | ---: |
| JP | 52 | 15 | 20 | 14 | 13 |
| KR | 143 | 38 | 62 | 45 | 24 |
| SC | 148 | 54 | 68 | 29 | 18 |
| TC | 183 | 56 | 77 | 48 | 27 |
| HK | 92 | 29 | 41 | 26 | 20 |
| Total | 618 | 192 | 268 | 162 | 102 |

[Control results by edition](controls.tsv) use the existing two-size regional test at 192 and 384 ppem. Of 162 previously favouring another region, 24 moved to local, 52 became ambiguous and 86 still favoured another region. Sixteen local results became ambiguous. Another 16 moved from ambiguous to another region. The combined whole-character ink and counter screen changed from 498 to 500 passes, with 16 gains and 14 losses. These figures do not establish a general improvement in character identity.

[Isolating the changed part](component-tests.tsv) and comparing the 96 × 96 normalized masks to the hidden original produced 371 closer matches, 187 farther matches and one tie. In 59 cases the original could not be split by the segmenter. These measurements use the same segmentation assumptions as the builder. Sans and Sans Mono also share many outlines, so repeated results across editions are correlated.

## Which alternatives to carry forward

[Candidate counts](candidates.tsv) cover the 61,974 baseline two-part mappings with at least one applicable rule. The compiled clearance test rejected 63 proposed swaps. Of the 5,480 survivors, 2,460 had a destination-labelled chart figure. Using the first such label in sorted order for both drawings, 80 changed from flagged to passing and 65 went the other way. Of 3,020 with only an identity reference, 89 gained and 113 lost a pass. The chart samples and the hidden tests measure different things.

| Source | Chart comparisons | Tests against other hidden characters | Selected |
| --- | --- | --- | ---: |
| JP | [658](charts-JP.tsv) | [Donor pairs](transfer-JP.tsv) | 60 |
| KR | [1,199](charts-KR.tsv) | [Donor pairs](transfer-KR.tsv) | 10 |
| SC | [1,578](charts-SC.tsv) | [Donor pairs](transfer-SC.tsv) | 118 |
| TC | [1,384](charts-TC.tsv) | [Donor pairs](transfer-TC.tsv) | 65 |
| HK | [661](charts-HK.tsv) | [Donor pairs](transfer-HK.tsv) | 0 |

- [Whole-character evidence](families.tsv) groups changes by exact edition, axis, side, component and comparison language. A gain requires a local-share increase above four percentage points at both sizes and a passing ink and counter screen. A loss of over four points at either size or a newly failed screen vetoes reuse across that family. Two gains with different structures and no veto give repeat status. Removing the tested structure before looking at its peers left only 43 testable cases with repeat status. Ten improved, five worsened and 28 were unclear. The [102-row family shortlist](shortlist.tsv) is a diagnostic result of this test plus a local chart pass.
- [Donor-specific tests](transfer.py) compare the exact old and new donor contours to unrelated hidden characters in the same slot. Exclude donor and witness glyph IDs and duplicate neighbours. Score only where a hidden local component and its matching alternate differ. Require at least two gains of over four points and no equivalent loss. This found 1,849 repeat cases, 2,376 conflicting cases and 1,255 with too little support.
- [The working overlay](selected.tsv) requires donor-specific repetition, no whole-family veto, a passing destination chart and no increase in chart distance. Of the 253 selected mappings covering 212 code points, 18 also show whole-family repetition and 235 have sparse whole-family evidence. Of these 253, 238 already passed the chart screen and 15 newly passed. These are selection conditions, so the selected set cannot serve as an independent accuracy estimate. HK lacks a destination figure for all 661 changes here. Its alternatives remain in the comparison build.

## Replay

Unpack the five Nested-Study artifacts under fit and the five Treatment-Study artifacts under choice, each with style-region directories directly underneath. Use dependencies and the pinned chart inputs from the [earlier study](../nested/README.md). The [build workflow](../../../../.github/workflows/context-studies.yml) regenerates the fonts and receipts. For a new source revision, rerun the measurements before updating the pinned input run in the [overlay workflow](../../../../.github/workflows/component-transfer.yml). The subset builder compares outlines, variation tuples, axes, avar and both sets of metrics with the comparison fonts.

```sh
d=work/qa/regional/treatment
python "$d/charts_test.py" fit choice inputs charts.db results
python "$d/components.py" choice results
python "$d/summary.py" choice results
python "$d/transfer.py" fit choice results
python "$d/select_pairs.py" choice transfer results
python "$d/proof.py" choice results/proof.png
```
