# Regional outline checks and coverage planning

The [GitHub workflow](../../../.github/workflows/regional-preflight.yml) runs on relevant changes to main and by manual dispatch. It compares the JP, KR, SC, TC and HK editions of Sans, Sans Mono and Serif. It has read-only repository access and publishes diagnostic artifacts. Release creation is separate.

The [neighbour study](neighbours/README.md) adds 11,065 experimental mappings across the 15 existing editions. Its smaller download retains 2,091 with a destination chart pass and no flagged balance or donor conflict. The study includes source traces, counterexamples and per-edition audits.

The [regional stroke contact study](joins/README.md) measures 3,476 proposed replacements for Fit and Neighbour. It keeps 330 in a separate comparison subset. Applying all replacements reduced the pass count on destination charts.

## Where to spend review time

1. Inspect the [published review queue](review.tsv) first. Among 1,512 v0.108 Regular additions, 12 have a stable difference in enclosed spaces at 192 and 384 ppem. Only three of those have a destination-region reference (Sans Mono SC U+2A8C3 and TC U+2A7A6 and U+2ED7D). Two more vary with size. The other 174 have matching counts but share a donor with a flagged reconstruction. These 188 entries cover 107 characters. A flag calls for diagnosis. A clear result leaves other possible errors untested.
2. Open [donor groups](experiment/groups.tsv) to trace a problem to the same style, region, component, position and host glyph. The 476 rows link 177 published and 1,145 prospective mappings to flagged controls. Three published links overlap the 12 stable differences. A single mapping can occur under both components. Inspect both sides, their spacing and neighbouring strokes before identifying a cause. After changing a rule, replay every affected target and retest on held-out characters.
3. For growth, use the [highest-impact missing components](priorities.tsv) in each edition. In 233,327 cases a single positional form lacks sufficient evidence. For instance, right-side 攴 is the only such gap in 39 SC Sans characters and left-side 鳥 in 34 HK Sans characters. Find additional local examples with different neighbours or document an original drawing against a local specimen. Recheck fit and identity individually before counting any increase in coverage.
4. Use the [source ledger](../../local-forms/ADDITION-SOURCES.tsv) to inspect the two donors, two corroborating characters and chart location together. A chart figure from another source can help identify the character. It cannot settle local stroke treatment. Keep such cases labelled as regional analogies. Even agreement between two reconstructions can reflect shared bias.

## Why local provenance alone is insufficient

In Taiwan Sans the left side of 䒄 (U+4484) has a horizontal stroke. All five language settings give the same donor glyph. Reconstructing 艀 and 艒 from it passed the old screen and missed the rising stroke in both withheld Taiwan originals. The same host appears in proposals for U+26A14, U+26A19, U+26A23, U+26A45, U+26A79 and U+2E38F. The last row below also illustrates how placement can affect a regional comparison.

![Actual donors, reconstructions, hidden references and alternative forms for six controls](experiment/holdout.png)

## How the checks work

- Verify the ordered components against two pinned descriptions. For each positional component select two qualifying hosts from the destination face with different neighbours. Require four distinct characters. Check the actual shaped glyph ID when drawing. Across the two preflight samples the constructor blocked 2,284 injected regional substitutions carrying otherwise valid labels.
- Cache measured components per font, edition, pinned inputs, code and library versions. Use a spatial index for compatible bounds. Remove the hidden targets and aliases before choosing supporting examples. Recompute decisions on each run. Compare the original controls and donor records with the archived version and replay all 1,512 variable additions at both weight endpoints. Exact replay detects drift. Stroke balance and intermediate weights still need independent assessment.
- On held-out targets, compare the reconstruction against native alternatives in the same em coordinates. Only pixels where the native shapes differ vote. At both sizes require at least 60% agreement against every distinguishable alternative for a local preference, or at most 40% against the same strongest rival for an other-region preference. Report ambiguous, shared and indistinguishable forms separately. These thresholds are screening choices. Placement, stroke thickness and design conventions can affect them.
- Check whole-character enclosed spaces independently at both sizes against the labelled chart figures for the released supplements. Share the chart extraction across editions. Changes to the four baseline TSVs in this directory fail the comparison job and leave the new reports available for inspection.

### Measured results

[Control breakdown](controls.tsv). Counts in the last four columns are restricted to reconstructions passing the old screen.

| Sample | Hidden | Rebuilt | Old pass | Local | Ambiguous | Other region | Shared |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 3,750 | 467 | 444 | 94 | 61 | 47 | 242 |
| Distinct regional forms | 11,250 | 1,209 | 1,133 | 541 | 376 | 216 | 0 |

The contrast sample deliberately selects variant-bearing characters from the eligible pool. Only a fraction can be rebuilt. These figures cannot estimate accuracy for the whole repertoire.

A third sample of 11,250 withheld mappings tested a preference for local component hosts whose corresponding slot visibly changes under another language setting. The alternate glyph supplies comparison evidence only. Geometry still comes entirely from the destination face. With no fitting alternative the experiment retains the original construction. Of 1,150 rebuilt mappings, 551 changed host records.

| On the same 1,150 reconstructions | Original | Prefer region-sensitive examples |
|---|---:|---:|
| Old screen and both enclosure checks pass | 1,028 | 1,034 |
| Above plus local preference | 454 | 468 |
| Other-region preference across all reconstructions | 281 | 250 |

Other-region preferences rose from 26 to 28 in KR Sans. Structural passes with local preference fell from 22 to 19 across Serif. Keep both options visible. See [Sans](experiment/Sans-paired.tsv), [Sans Mono](experiment/SansMono-paired.tsv) and [Serif](experiment/Serif-paired.tsv).

### Discovery boundaries

The [coverage table](coverage.tsv) accounts for 102,999 Han code points in each of 15 editions. Discovery found 9,021 candidate mappings across 1,893 distinct characters outside the prior inventory. The two methods produced identical outlines in 1,307 cases and different outlines in 3,015. The second method had no contrasting pair in 2,238, no suitable fit in 2,421 and competing structures in 40. None are counted as approved additions. Confirm the target independently, check previous mappings and inspect any conflicting regional evidence before export.

The current constructor handles simple left/right and top/bottom forms. The pinned primary description file identifies Unicode 16.0 and leaves 4,910 targets per edition without a usable description in this scan. For each Unicode update, revise the version and Han ranges together, pin updated descriptions and charts, update the chart URL in the workflow, and inspect changed cases before accepting new baselines. Keep the old release replay reproducible. Additional modern styles need their own host evidence and calibration. Kangxi, archaic and seal designs need their own historical sources. The dedicated 8/10/12 px designs remain a separate research task.

## Reproduction

Follow the [workflow](../../../.github/workflows/regional-preflight.yml) for pinned dependencies, checksummed v0.108 archives, source descriptions and charts. Its regional-review artifact contains the complete per-edition inventories, candidate host pairs, test outputs and review tables. Run from the repository root with the extracted reports directory. The paired trial and proof are separate reproducible experiments.

```sh
for style in Sans SansMono Serif; do
  python work/local-forms/preflight.py "$style" inputs released reports component-cache
  python work/local-forms/paired.py "$style" inputs paired component-cache
done
python work/local-forms/check_release.py inputs released reports
python work/local-forms/summarize.py reports summary
python work/qa/regional/experiment/group.py reports groups.tsv
python work/qa/regional/experiment/proof.py inputs reports holdout.png
```

### Timing

Each run timed the constructor and original control command sequentially for JP, TC and SC Sans, including Python startup. The new path also emits the two-size contrast checks. In both runs the original recipe and control TSVs matched the released files byte for byte. Baseline used the previous implementation at 72af8cdc. Cold starts with an empty component cache, then warm reuses it. All times are total wall seconds for the three editions.

| Local run | Baseline | Cold | Warm | Warm reduction |
|---|---:|---:|---:|---:|
| Concurrent workloads | 147.77 | 90.29 | 69.11 | 53.2% |
| Lighter load | 62.98 | 43.82 | 27.21 | 56.8% |

These two observations exclude full discovery, chart audits and packaging. The effect varies by edition. JP in the first run went from 24.25 to 25.10 seconds warm.
