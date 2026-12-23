# Private mapping candidates

The [standard Unicode links](unicode/README.md) are kept separately. The private-profile planner continues to use the versioned candidates described below.

These tables link original records to [unencoded drawings](../glyphs/README.md). They contain no release membership, compiled GIDs or outlines. They are review data. A single candidate does not establish a verified match.

Keep the repertoire, edition, original position and private scalar together. A source position can have several inputs. Different sources may assign unrelated meanings to the same scalar. `standard_references` records comparison evidence. `forms` holds candidate IDs and `vertical` holds explicitly drawn vertical alternatives. A dash means no recorded value. Do not pick the first candidate or fall back to another source.

For example, `U+E76C` links to `g00000134` in [Adobe-GB1](Adobe-GB1.tsv) and `g00003813` in [Adobe-CNS1](Adobe-CNS1.tsv). The standard references are € and 𠠬 respectively. Conversely, three [historical EACC](EACC.tsv) positions for 台 retain separate IDs even when they point to the same candidate drawings. The editable punctuation drawings stay unchanged when their encoding changes. The old Marks v1 records are retained for historical inspection only; the active design is [eleven private variation sequences](../PUA-and-IVS.md#chinese-name-and-title-marks--adopted-variation-sequence-design), not private scalars. The feature is restricted to HK, TC (Taiwan) and SC (mainland China) in explicitly named `Name and Title Marks VS` and `Name and Title Marks Default` releases.

## What the first search covers

| Records | Source of candidate forms | Inputs with at least one candidate |
| --- | --- | ---: |
| Adobe-GB1, Adobe-CNS1, Adobe-Japan1 | Non-private aliases of the same CID within each [pinned CMap](../../tools/mark_sources.json), then SC, TC and JP respectively | 106, 4,778, 0 |
| EACC | [2004 reassessment](../reports/future/eacc-2004.tsv) destinations only. Never use the conflicting Adobe-CNS1 aliases for EACC | 233 |
| CBETA | Direct `unicode` column of the two [pinned tables](../../tools/regional_sources.json). Exclude normalized substitutes and inferred decompositions | 6,481 |
| Project marks (retired experiment) | [Marks v1](Marks.tsv) historical horizontal and vertical drawing links; excluded from the active release profile | 8 historical |

The EACC and CBETA searches consider the five original Noto faces individually without selecting a regional base. The initial donor search retained a candidate only where both Regular masters supplied a drawing for the same reference and face. Each distinct pair of original donor names received one stable ID. The identifiers persist independently of later source changes. CBETA gaiji are partitioned by ID prefix. The Sanskrit table stays separate for editing.

The [GJ inventory](../reports/future/gj.tsv) already supplies 9,420 inputs and 75 possible IVS references. These require direct comparison to their exemplars. With the [CNS audit inputs](../reports/legacy-text.md#cns-and-unicode), the planner also reads Taiwan's two private tables, preserving both positions for `U+FFE80`. Without those files the planner reports 20,680 unlinked inputs explicitly. Neither inventory claims a reviewed drawing here.

## Inspect and verify

From the repository root with Python and fontTools, run the following commands. The first three need no network. Supply the same March and October files as the CNS audit for the fourth. The final command verifies source hashes and replays the initial candidate search. Add `--offline` for a populated Git blob cache.

```sh
python tools/plan_glyphs.py Sans-Regular --scalar E76C
python tools/plan_glyphs.py Serif-Regular --profile EACC --scalar E8D0
python tools/test_glyph_sources.py
python tools/plan_glyphs.py Sans-Regular --cns-inputs INPUT_DIRECTORY
python tools/audit_glyph_references.py CACHE
```

The [planner](../../tools/plan_glyphs.py) joins these tables to [release profiles](../reports/future/release-profiles.tsv) only for inspection. Single and multiple count candidate choices. Unresolved means an input record lacks a drawing link. Unlinked means the inventory itself was unavailable. The planner rejects private inputs that would override standard text, conflicting assignments within one selection and dangling references. It emits no installable font or automatic mappings.

Before packaging, record verified form decisions per source edition and master separately from these candidates. Preserve the source IDs, check the [regional Unicode base](../reports/unicode-targets.md), include required components and layout alternates, then allocate output GIDs. Keep compiled fonts, subsets and release archives out of the drawing catalogue.
