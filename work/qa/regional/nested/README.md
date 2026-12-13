# Building from regional components inside other components

[Builder](../../../nested-forms/build.py) · [Workflow](../../../../.github/workflows/context-studies.yml) · [Variable TrueType studies and recipes](https://github.com/c933103/cjkfont1/actions/runs/49075680716) · [Coverage by edition](coverage.tsv)

These are working drawings. Each mapping is one code point in one style and one region. The five build artifacts cover Sans, Sans Mono and Serif. Prior releases, KX, the other styles, historical forms and the separate pixel research task are unchanged. Study files retain unresolved drawings for investigation. Do not use the counts below as approved coverage.

| Region | Previous study | Current study | Change |
| --- | ---: | ---: | ---: |
| JP | 11,531 | 12,045 | +514 |
| KR | 15,127 | 15,750 | +623 |
| SC | 25,255 | 28,168 | +2,913 |
| TC | 22,018 | 23,777 | +1,759 |
| HK | 16,919 | 16,538 | −381 |
| All mappings | 90,850 | 96,278 | +5,428 |
| Distinct code points | 10,941 | 12,464 | +1,523 |

Relative to the [previous two-part study](../construction/README.md), 7,087 mappings entered and 1,659 left. Across the union of editions 1,555 code points entered and 32 left. The builder skips the native cmap and the existing local supplement list. These totals exclude both. A code point in one edition can still be absent in fourteen.

## How a drawing gets made

1. **Resolve structure before looking for strokes.** Select one destination reading in the primary decomposition data, falling back to a globally unique reading if the destination has none. Require the same reading in CJKVI, either unqualified or marked for this destination. Apply the rule to the target, the source characters, the supporting examples and the intermediate components used for decomposition. A unique reading provides structural evidence only. It does not establish local stroke treatment.
2. **Look up position as well as identity.** Try a two-piece construction first. There are 89,515 direct results and 2,505 where destination evidence resolves competing primary readings. For another 4,258 the [nested search](../../../nested-forms/nesting.py) divides one part again. This includes 648 explicit three-piece descriptions. For example, in ⿰亻⿱夂女 the builder seeks 夂 at the top of a right-hand component and 女 at the bottom of a right-hand component. A top-level 夂 alone cannot substitute for that context.
3. **Reuse actual contours.** Each part needs a source and a corroborating example in the same regional face. Three-part assemblies use six distinct characters and glyph IDs. Compare the boxes of the parent, its neighbour and both children. Keep the best 32 candidate combinations for [joint fitting](../../../nested-forms/assembly.py). Move intact contours on the two composition axes, preserving the same translations at both variable masters. Reference images never supply points. This cannot redraw an unsuitable stroke weight.
4. **Rebuild both sides of a corrected division.** Apply [reviewed landmarks](../../../nested-forms/families.py) before selecting witnesses and extracting smaller components. If a required landmark is missing or ambiguous, discard both halves. Otherwise remeasure the two complementary contour groups after a correction. Check sampled ink separation at 200 ppem across named weights and endpoints. Reopen each compiled part and check mappings and endpoint outlines. The artifact's recipes.tsv records source characters, glyph IDs, contour indices, witnesses and translations.

## Two failures that changed the builder

**U+2A539, SC Sans Mono.** Both the source 鼫 and the witness 䶆 assigned the last hooked stroke of 鼠 to the right-hand component. The 19 warnings linked to one 䶆 cut were a useful lead. In the image, the grey stroke adjacent to the red pair of lower stems belongs to 鼠. The corrected construction uses 鼴 and 䶈 as a new pair after fitting the complete component.

![Source and witness omitted the same hook, then a new pair preserved it](hook.png)

The rule identifies all three lower stems by their bounding boxes in the left-hand SC form of 鼠. It is specific to the measured Noto faces. It changed the split in 䶅, 䶆, 鼨, 鼩 and 鼫 in Sans and Sans Mono. Serif already had these landmarks. Of 78 earlier mappings using left-side 鼠, **35** omitted the stroke in both examples. Eight could be reassembled. The search found no valid replacement for 27. All 51 retained mappings include the three landmarks in both source and witness. Across the entire SC build, including the opposite halves, 28 mappings left and seven entered. [Before and after by target](landmarks.tsv)

Eight of the 35 defective drawings passed the chart screen. All eight reassembled drawings trigger an enclosure warning. Neither result settles character correctness. In particular, thin white gaps can close when rasterized. Keep checking the contours themselves.

**U+201F4, TC Sans.** The first division took an extra horizontal below 大 from 挎. The revised builder checks both children against separate local standalone glyphs when available. It tries nearby seams if the combined normalized mask error exceeds 0.14, changes the cut for an improvement above 0.09 and rejects an error above 0.65. These are experimental search parameters. The new result takes 大 from 捺 with 洿 as witness. The extra bar is gone. The distance to T6-256F still exceeds the screen threshold.

![Comparing the erroneous extra horizontal and the replacement](transition.png)

![Three sources, compiled result and regional chart reference](proof.png)

## Where the evidence runs out

The earlier secondary lookup discarded region qualifiers. In **7,998** prior mappings at least one reading lacked eligible secondary support. This measures evidence gaps, not the number of incorrect drawings. The builder reconstructed 6,373 under the revised rules and left 1,625 out. Another 34 prior mappings were absent for other reasons.

- [Missing evidence](held.tsv) groups the 1,625 by 544 region and character combinations. Groups overlap. For 肌 the primary readings are ⿰⺼几 for HK and ⿰月几 for KR. The secondary file has neither an unqualified reading nor one tagged H or K. These two checks affect 29 HK and 28 KR mappings respectively. Approving another region's convention would hide the uncertainty.
- [Recurring contour groups](cuts.tsv) identifies 859 exact source or witness cuts involved in two or more chart warnings. The table distinguishes actual outline use from corroboration and includes the direct drawings in the impact count. A warning can come from either side or from spacing. Investigate a repeated cut against intact local hosts before changing a family rule. After a change rerun both halves, including their uses as witnesses and inside other parts.
- [Chart results](chart-results.tsv) cover all 6,763 regional and nested results. At weight 400, 3,176 of 4,135 with a local figure and 2,173 of 2,628 with only another source's figure passed. The latter test concerns identity only. None of the 591 nested HK results had a local reference figure. The 89,515 direct results are outside this chart comparison. The screen compares enclosed spaces and the greater of the two mean ink distances, with a 1.6 pixel threshold on an 80-pixel normalized image plus padding. If several figures qualify, it prefers matching enclosure counts, then the closest. These are optimistic similarity checks.

### Hidden originals

Samples were chosen by code point hash before fitting. Exclude their local glyph IDs, including aliases, from donors and standalone comparison shapes. Compare reconstructed Regular glyphs against the hidden originals and compare regional differences at 192 and 384 ppem. Counts include repeated characters across editions.

| Method | Hidden | Constructed | Passed ink and enclosure checks | Local preference | Other preference | Shared | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Regional choice](regional.tsv) | 3,750 | 1,902 | 1,598 | 760 | 223 | 461 | 458 |
| [Nested](nested.tsv) | 18,000 | 471 | 387 | 67 | 44 | 261 | 99 |

The last four columns partition constructed cases independently of the ink test. Nested reconstruction reached only 2.6% of its sample. In the 111 nested cases where the comparison expressed a preference, 44 favoured another region. These are selected samples and cannot give a project-wide accuracy rate. In the [comparison with the first nested run](recheck.tsv), 45 common local chart results moved from flagged to passing and 15 went the other way. For common hidden reconstructions one improved and four regressed. The results do not demonstrate a general accuracy gain.

## Reproduce

Use the dependencies and input fetching steps in the workflow. For the chart step also place the Unicode 18 U*.pdf files named in [the pinned checksums](../../../hk-growth/references.sha256) in inputs as in [regional preflight](../../../../.github/workflows/regional-preflight.yml). The illustrations use DejaVu Sans. Unpack each run's five artifacts into a shared directory for that run, with one style-region subdirectory per edition. Use [prior](https://github.com/c933103/cjkfont1/actions/runs/49073732550), [first](https://github.com/c933103/cjkfont1/actions/runs/49074845418), [refined](https://github.com/c933103/cjkfont1/actions/runs/49075170515) and [studies](https://github.com/c933103/cjkfont1/actions/runs/49075680716). To regenerate studies from scratch run the build loop with an empty destination.

```sh
python work/nested-forms/test_nesting.py
version=$(cut -d. -f1 work/qa/unicode-version.txt)
for region in JP KR SC TC HK; do
  for style in Sans SansMono Serif; do
    python work/nested-forms/build.py "$style" "$region" inputs component-cache studies --ranges "work/coverage/han-$version-ranges.txt"
  done
done
d=work/qa/regional/nested
mkdir -p results
for run in first refined studies; do
  python "$d/charts.py" "$run" inputs charts.db "$run.tsv"
done
python "$d/summary.py" inputs prior studies studies.tsv results
python "$d/dependencies.py" inputs prior studies studies.tsv results
python "$d/recheck.py" first studies first.tsv studies.tsv results/recheck.tsv
python "$d/landmarks.py" refined studies refined.tsv studies.tsv results/landmarks.tsv
python "$d/proof.py" studies charts.db results/proof.png
python "$d/transition.py" first studies results/transition.png
python "$d/transition.py" refined studies results/hook.png --hook
```

For a Unicode update, review and pin the repertoire, both decomposition snapshots and the charts together. The chart cache invalidates when pins or chart extraction code change. Rerun the hidden tests and compare both gained and lost mappings. Historical artifacts may expire. The linked runs identify the commits used for rebuilding.
