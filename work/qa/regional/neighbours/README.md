# Matching the neighbouring component

[Full experimental variable fonts and recipes](https://github.com/c933103/cjkfont1/actions/runs/49091483947) · [Screened experimental subset](https://github.com/c933103/cjkfont1/actions/runs/49091913607) · [Per-edition results](coverage.tsv) · [Builder](expand.py)

The new builder fills gaps left by the [Fit Study](../fitting/README.md). It adds 11,065 experimental mappings in 121 variable TrueType parts across Sans, Sans Mono and Serif. The combined studies now contain 121,682 mappings. The number of distinct code points in their union rose from 13,356 to 13,619. Of the 4,048 code points in this addition, 3,785 were already in another edition. All counts exclude the native cmap of the edition being built and the existing supplement target list. The two study families are separate from installed releases.

The smaller download contains 2,091 of those mappings covering 1,219 distinct characters, including 140 new to the earlier union. Choose one download for testing alongside the Fit Study. Installing both duplicates the screened characters. Each edition needs the matching regional face. Neither download establishes correctness.

| Edition group and audit | Drawn | Destination figure | Passed that figure | Other figure only, passed | Screened subset |
|---|---:|---:|---:|---:|---:|
| [JP](audit-JP.tsv) | 2,959 | 1,463 | 1,140 | 1,069 | 1,030 |
| [KR](audit-KR.tsv) | 2,719 | 185 | 128 | 1,963 | 112 |
| [SC](audit-SC.tsv) | 1,064 | 714 | 461 | 252 | 427 |
| [TC](audit-TC.tsv) | 1,569 | 825 | 612 | 515 | 522 |
| [HK](audit-HK.tsv) | 2,754 | 0 | 0 | 2,287 | 0 |
| Total | 11,065 | 3,187 | 2,341 | 6,086 | 2,091 |

## Why the same donor can still fail

![Two paired reconstructions and a new HK drawing](proof.png)

The first two rows use exactly the same contours for 淆. The right-side donor is U+5004 in both editions. Shaping that donor in the destination face is insufficient to select the intended local variant of 肴 in 淆. Both reconstructions passed the whole-character ink and counter checks. The other comparison shows different donors for 襚, yet the KR result still favours a rival. Percentages cover only pixels where a hidden local original differs from its strongest rival at 384 ppem.

The last row shows HK U+201AF. In an initial search, two wrong cuts agreed. The extraction from 侀 included part of 刑 and the extraction from 侞 included part of 如. Both returned six contours for 亻. Of 444 tagged local hosts, 409 had the two-contour, one-island form. On the other side, all four available 川 examples lost the leftmost stroke. The [partition check](guard.py) now requires three strokes there, restores a uniquely identifiable missing contour and remeasures both halves together. The new drawing takes 亻 from 佝 and 川 from 汌, corroborated by 偎 and 圳. It passes an identity comparison. No HK chart figure was available for this target.

## Build procedure

1. Use the pinned, independently corroborated decompositions from the earlier study. Both outline donors must be explicitly tagged for the destination and shaped in that edition. A corroborating host normally satisfies the same condition. If the slot has no tagged pair, a second example with a unique corroborated description and the same glyph ID under all five language settings in this face can serve as a witness. A shared witness never supplies points. Require matching island and hole counts, bounds within 55 units and at least 90% mutual ink agreement allowing a one-pixel halo on a 32-unit grid. Tagged pairs retain the original 86% threshold. Of 11,065 additions, 8,866 used at least one shared witness. In the subset, 1,519 of 2,091 did so. The audits distinguish both groups.
2. Before pairing, count contours, connected ink islands and holes per position. Deduplicate glyph IDs and host descriptions. For six or more examples with a strict majority pattern, reject patterns below one sixth of the examples. Rejection invalidates both halves. The 亻 and 川 checks also apply to small families. This may reject legitimate uncommon forms.
3. Search the full set of corroborated placements using an eight-coordinate spatial index. Both donor boxes must match what the opposite donor expects within 90 units. Rank both ways by facing edge and ink mass across 16 strips, full-em mask differences, box distance and witness agreement. Try the best 32 pairs with four distinct host characters and glyph IDs. Retain intact contours with translations of at most 35 units per side and no shortening. Check both variable endpoints against the compiled output.
4. Reopen and rasterize each component at 200 ppem. Reject contact at the named weights, endpoints and adjacent midpoints. This removed 234 proposals. Recompilation left 101,395 mapping-weight tests with no detected contacts. The sampling was 13 positions per Sans or Serif mapping and three per Sans Mono mapping. Contact between sample points remains possible.
5. Use the [pinned chart comparison](../nested/charts.py) after drawing. Prefer a source for the intended destination. Among eligible figures, prefer matching enclosure counts and then shorter distance. A pass requires matching enclosures and distance at most 1.6. A non-destination match provides identity evidence only. Choosing among eligible figures can overstate the pass rate.
6. At weight 400 and 160 ppem, [compare](analysis/balance.py) the two parts with the corresponding relationship in each intact source. Flag a ratio of estimated stroke widths more than 20% outside the range from the two hosts (W), a difference in component dimensions more than 0.06 em beyond that range (D), or a difference in ink centroids beyond that range by over 0.06 em (P). Width uses twice ink area divided by raster perimeter. These are experimental warnings, sensitive to density and stroke orientation. There were 407 W, 134 D and 63 P flags affecting 578 mappings.
7. For the [smaller subset](analysis/screened.py), require a destination chart pass, no balance flag and no exact donor contours implicated in a failed whole-character control or a control favouring another region in the same edition and slot. This conservative veto includes both sides even when only one is at fault. The absence of a veto can mean no relevant control exists. The packaging job checks receipt hashes, outline points, variation tuples, axes, avar, and both sets of metrics.

## What the tests establish

The previous construction succeeded on 11,351 of 22,500 hidden edition-character pairs. This run attempted the remaining 11,149 with the same exclusions. All 1,500 sampled characters per edition and their glyph aliases under every language were withheld from donors, witnesses and consensus. Another 729 were drawn and cleared, bringing reconstruction to 12,080. Of those 729, 533 passed the whole-character ink and counter screen. In the separate two-size regional comparison 244 favoured the local original, 191 favoured another region, 250 were ambiguous and 44 were shared. KR and TC had more rival preferences than local preferences. These are enriched samples, with correlated outlines across editions. They cannot estimate accuracy for the selected download.

The [comparison without the new partition checks](partition-test.tsv) recovered 1,209 hidden cases with 755 passes (62.4%). The stricter run passed 533 of 729 (73.1%). Among 720 shared cases, 14 gained a pass and six lost one. Of 489 dropped cases, 237 had passed. Nine were newly recovered and seven passed. The change in pass rate comes mostly from excluding cases. For comparison, the unrestricted run produced 15,839 additions, including 10,135 chart passes across both reference types. Its fonts were discarded from consideration.

### Choosing between earlier drawings

The [separate paired test](votes.tsv) uses 618 earlier replacements and keeps the unchanged side fixed. Rank local examples by the other component's unshifted em mask and facing profile. Exclude the actual donors, witnesses, duplicate neighbours, hidden targets and aliases. On at least 24 differing pixels in normalized 48 × 48 masks, require 60% agreement with the proposed alternative in five of seven nearest examples. The all-peer comparison requires the same fraction of supporters across all eligible examples. Each alternative is compared to the original, with abstentions reverting to the original.

| Choice | Changed | Part closer / farther | Local preference | Rival preference | Whole pass |
|---|---:|---:|---:|---:|---:|
| Original | 0 | — | 192 | 162 | 498 |
| All alternatives | 618 | 371 / 187 | 268 | 102 | 500 |
| All-peer vote | 88 | 65 / 13 | 206 | 148 | 502 |
| Nearest seven | 184 | 137 / 31 | 217 | 142 | 498 |

In HK Sans and Sans Mono 杪, zero of seven supported changing 木. Both voting methods retained the earlier drawing. The nearest vote accepted 1,507 of the 5,480 experimental alternatives, but the whole-character test showed no net gain over leaving the baseline intact. Those swaps were not applied to either download. The new construction search uses the facing profiles to rank source pairs. It does not use these votes as approval.

## Reproduction

For the paired partition test, run [ablation.py](analysis/ablation.py) with the same arguments as expand.py in an empty output directory. Run [compare.py](analysis/compare.py) with the unguarded root, guarded root and output TSV as its arguments.

The [construction workflow](../../../../.github/workflows/neighbours.yml) pins the earlier study artifacts. The [subset workflow](../../../../.github/workflows/screen-neighbours.yml) pins the resulting full build. When artifacts expire or sources change, rebuild the preceding studies, refresh the chart and control evidence and update both run IDs. The range file comes from the project Unicode version. New characters also need corroborating descriptions. The script below assumes the full build is unpacked under result, the earlier Treatment Study under choice, and the pinned chart PDFs under inputs. Use the earlier [chart setup](../nested/README.md) and workflow dependencies.

```sh
d=work/qa/regional/neighbours
mkdir -p metrics review
for face in result/*-*/; do
  python "$d/analysis/balance.py" "$face" metrics
done
python "$d/analysis/references.py" result inputs charts.db charts.tsv
python "$d/analysis/report.py" result charts.tsv metrics review
python "$d/analysis/vote_test.py" choice result review/votes.tsv
python "$d/analysis/sheet.py" result review/proof.png
python "$d/analysis/screened.py" result screen review
```
