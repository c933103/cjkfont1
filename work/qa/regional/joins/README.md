# Regional differences in stroke contact

[Screened variable fonts](https://github.com/c933103/cjkfont1/actions/runs/49103604806) · [All experimental alternatives and paired evidence](https://github.com/c933103/cjkfont1/actions/runs/49103226548) · [Edition totals](coverage.tsv)

These drawings replace individual mappings in the [Fit](../fitting/README.md) and [Neighbour](../neighbours/README.md) studies. Coverage is unchanged. The smaller archive contains 330 replacements for 277 code points. Of these, 318 belong to Fit and 12 to Neighbour. Keep the earlier drawing for every other target. These are separate experimental font families. No public release has changed.

## A shared drawing can hide a regional difference

![Four paired control reconstructions at weight 400, with both local sources highlighted](proof.png)

For SC Sans 淆, the previous source 倄 uses one drawing across all five language settings. Its crossed top strokes touch the diagonal below. The two local examples 崤 and 餚 support separation. The new builder fits both to the original slot, then moves 氵 ten units left on a 1,000-unit em to clear the join. Local agreement on disputed pixels went from 7.5% to 61.1% at 192 ppem and from 8.0% to 63.6% at 384 ppem. This case motivated the method and is included in the totals. Treat it as a diagnostic example.

KR Sans 隘 also improved. TC Sans 螖 moved closer on the regional comparison while the enclosure counts still differed at one size. KR Sans Mono 姶 went the wrong way. A high score on regional differences cannot establish character identity.

## Paired test on native characters

The test uses the same 1,500 hidden characters per edition and excludes glyph aliases across five language settings. Among 12,080 reconstructed controls, 536 had a proposal and 417 survived compiled checks. All other drawings stay fixed. The counts below cover those 417 changes only.

| Measure | Earlier | Rebuilt |
|---|---:|---:|
| Whole-character ink and enclosure pass | 268 | 306 |
| Local preference | 143 | 171 |
| Another regional preference | 104 | 74 |
| Ambiguous or shared | 170 | 172 |

There were 57 whole-character gains and 19 losses. Eighteen controls moved from another regional preference to local and three reversed. Sans Mono JP lost two whole-character passes. Serif SC gained three rival preferences. The sample is enriched for language-sensitive forms. Some styles share outlines. These are correlated tests and the results cannot be used as an accuracy rate for previously undrawn characters.

## What survived on proposed additions

Of 4,610 proposed changes, 1,134 failed the compiled checks. The [comparison build](../../../../.github/workflows/joins.yml) contains the other 3,476 across 15 editions. For the 1,500 with destination charts, full replacement **reduced** passes from 977 to 913, with 111 gains and 175 losses. The remaining 1,976 had identity references only, with 202 gains and 187 losses. The full comparison is unsuitable as a default.

| Audit | Drawn | Local chart | Kept | Newly passing |
|---|---:|---:|---:|---:|
| [JP](audit-JP.tsv) | 370 | 225 | 41 | 2 |
| [KR](audit-KR.tsv) | 752 | 66 | 19 | 3 |
| [SC](audit-SC.tsv) | 773 | 554 | 131 | 15 |
| [TC](audit-TC.tsv) | 1,042 | 655 | 139 | 24 |
| [HK](audit-HK.tsv) | 539 | 0 | 0 | 0 |
| Total | 3,476 | 1,500 | 330 | 44 |

The [selection script](analysis/choose.py) requires a passing destination chart and a strict reduction in distance to the same figure. It vetoes a change if its internal counts fall outside both sources at any sampled weight, its stroke width estimate exceeds the tolerance, or the same transition in the same edition, component and slot has an adverse hidden example. A new whole-character failure or a drop over four percentage points in local agreement at either size counts as adverse. Absence of a counterexample can mean sparse evidence. Of 330 accepted changes, 286 already passed the chart check. These criteria select the subset and cannot independently validate it.

## How the drawing is constructed

1. [Index local examples](joins.py) for the same component, side and layout. Require an explicit destination tag and corroborated decomposition. Measure ink islands and enclosed spaces at 256 ppem. Allow the two groups of contours in the source host to touch, since some authentic hosts have contact. This can introduce segmentation errors. Require the alternate language version of a host to have different internal counts with compatible boxes and substantial mask overlap. Only the destination face supplies control points.
2. [Select two examples](draw.py) with distinct host structures and glyph IDs. Among similar local hosts, at least half must have the proposed island and hole counts. The previous drawing must match the counts of a contrasting form of one source. Both local examples must have matching contour endpoints and point flags, normalized mask overlap of at least 76%, and similar coordinates after fitting. The overlap is Dice similarity. Keep only two-part, unshortened recipes. Change at most one component.
3. Fit the proposed contour coordinates along the composition axis to the span of the previous thin master. Limit the span ratio to 0.80–1.24. Apply identical point displacements to both endpoints of each example. Average the two fitted local outlines point by point with integer rounding. This retains the mean weight deltas up to rounding. It does not guarantee exact stem width or correct semantic correspondence of control points.
4. Verify compiled endpoint coordinates, flags and contours. Check external contact at 200 ppem across named weights, endpoints and adjacent midpoints. When necessary, try moving the other side outward by up to 25 units with total translation capped at 35 units, then compile and check again. This adjustment was used in 838 final alternatives. Require the rebuilt side to retain its intended island and hole counts at weight 400 and 256 ppem.
5. [Audit internal contact and weight](analysis/weights.py) at 200 ppem across 30,628 mapping-weight samples including Regular. In 865 mappings at least one sample differed in island or hole count from both sources. In 20 the stroke width proxy fell outside the source range by a factor over 1.15. Width uses twice ink area divided by raster perimeter. The test cannot detect every join rearrangement with unchanged counts or every problem between samples.
6. [Compare both versions](analysis/paired.py) against the first eligible chart figure in sorted source order, preferring the destination. Other-source figures count only for identity. The [packaging workflow](../../../../.github/workflows/screen-joins.yml) checks input hashes and compares each subset glyph with its comparison original, including points, flags, metrics, variation tuples, axes and avar.

## Replay

Use the pinned artifacts and dependencies in the comparison workflow. Unpack its five result archives under study. The earlier Fit, Neighbour and Treatment directories below are fit, extra and choice. For chart inputs use the PDFs matching the project reference hashes. To regenerate the proof, retain the per-edition JSON indexes produced by joins.py in bank. Refresh the pinned artifacts and measurements when Unicode inputs, sources or dependencies change.

```sh
d=work/qa/regional/joins
mkdir -p weights report
for face in study/*-*/; do
  python "$d/analysis/weights.py" "$face" weights
done
python "$d/analysis/paired.py" fit extra study inputs charts.db pairs.tsv
python "$d/analysis/totals.py" study pairs.tsv weights report
python "$d/analysis/choose.py" study report screen
python "$d/analysis/proof_sheet.py" choice extra bank study report/proof.png
```
