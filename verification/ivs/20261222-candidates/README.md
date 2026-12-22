# CJKFont1 issue 1 · MJ correction and CAAPH candidate patches

This branch stores a review package against `7fceab4a590aa0418b83b43884d3a7f31c7f43e2`. It leaves the build inputs at that commit unchanged. No compiled fonts are distributed here.

## Check the series

From this directory in a checkout with the base commit available, run `sha256sum -c SHA256SUMS`, then `python3 check-series.py`. The script copies the five affected originals to a temporary directory, checks and applies each patch in order, checks the MJ change and CAAPH keys, and validates the saved build totals. It does not build fonts. For an independent build, apply these files in order in a clean disposable checkout at the pinned revision.

| Order | Patch | What to check |
|---|---|---|
| 1 | mj-fix.patch | For U+6B21 U+E0103, MJ014749, change the donor from U+E0100 to U+E0102 (CID 13800). This is the only changed row among 2,526. |
| 2 | caaph-trial.patch | 21 CAAPH registrations using protected Japanese variants. This completes stage 1. |
| 3 | caaph-regional.patch | Stage 2 adds 25 regional donors that matched the reference contours and metrics in the source screen. |
| 4 | stage3.patch | Stage 3 adds 21 candidates with identical normalized masks and visual review. |
| 5 | stage4.patch | Stage 4 adds 22 visually reviewed candidates with near-equal normalized masks. |

## Build evidence

The tables below count only saved builds. Each stage TSV lists both font digests per weight. All 72 archived TTC digests were independently recalculated and matched the corresponding rows. Shaping counts come from the recorded runs. The source resolver checks for stages 2–4 covered all 14 weights and 80 input faces, with no further changes to prior mappings or nominal forms.

| Stage | IVS | SVS | CAAPH | Weights built | Editions | Shaping checks |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 17,421 | 428 | 21 | 14 | 112 | 23,989,056 |
| 2 | 17,446 | 428 | 46 | 8 | 70 | 15,014,160 |
| 3 | 17,467 | 428 | 67 | No separate build claimed | — | — |
| 4 | 17,489 | 428 | 89 | 14 | 112 | 24,080,448 |

The complete stage 4 results supersede the earlier three-weight subset in replay.tar.gz. Extract stage-4-checks.tar.gz in a separate directory for all 14 weights. The targeted checks cover 10,080 selected-source outline and metric comparisons and 120,960 shaping cases. Check the exact integration commit before release. Visual screening does not establish exact reference outlines. Of 109 unresolved CAAPH pairs, 98 scored below 0.88 and 11 had no donor in the tested pool.

## Reproduction files

Extract `replay.tar.gz` into an empty directory. It contains the original investigation scripts, input tables, per-stage decisions, resolver comparisons, build logs, witness results and stage summaries. The dated notes describe what was available during each experiment. The table above includes the later build receipts. Some original scripts use local paths under /tmp and require the corresponding external fonts, workbook, registry files and pinned dependencies. See 01-initial/README-0830.md for the inputs and digests. Rendered sample sheets are omitted. Use the included drawing scripts with the identified sources for visual review.

The MJ workbook join covers all 2,435 provisional rows. The alternate screen flagged 204 with a better score in either style, 49 where both agreed on an alternate, and eight with both margins at least 0.02. Another 1,698 had no distinct alternate in the screen. These figures are overlapping review categories. Only the reviewed correction above is proposed, leaving 2,434 provisional rows.

The [preliminary review](review-top.md) flagged four false positives among the eight strongest alternatives. Four more require chart review. No alternate was adopted from this ranking. The source comparison image remains excluded. To recreate it with the original inputs, point review-top.py to the extracted mj-screen directory and local reference fonts.
