# Regional outline construction

[Regional component choices, hidden originals and comparison fonts](../qa/regional/treatment/README.md)

[Adaptive fitting, compiled fonts and measurements](../qa/regional/fitting/README.md)

[Earlier nested builder and family corrections](../qa/regional/nested/README.md)

[Previous two-part builder, compiled studies and comparison proofs](../qa/regional/construction/README.md)

[Regional checks, benchmark and component review queues](../qa/regional/README.md)

[Download the regional supplements](https://github.com/c933103/cjkfont1/releases/tag/v0.108-local-forms). Each archive contains JP, KR, SC, TC and HK directories. Select the required region explicitly. The supplement families cover additions to the earlier editions. Install the existing family first and list the Local Forms parts after it in the application's fallback list. Use one outline format per installation. The downloads include named static OTF parts at each native weight, variable CFF2 and TrueType parts, per-weight collections, a regional all-weight collection and a single-face OFF5 supplement per weight. Sans and Serif include the Android 400–900 collection and WOFF2.

## How a drawing gets its form

1. Read the target's ordered decomposition. The older recipe inventories supply only the code point and component identities. A differing regional decomposition or an ambiguous target is held. The constructor has no target image or target boxes as inputs.
2. Open the matching regional and stylistic Noto source file. A component host must have an explicit local-source decomposition in the pinned BabelStone IDS, agreement on the ordered operands in CJKVI and a single usable vector seam. Shape the host under the destination language. A second, different character in the same face must show the component on the same side, with a different neighbour and comparable contours, position and size. All four host characters must be distinct and differ from the target. Equal glyph IDs across sources do not authorize substitution.
3. Select a pair whose neighbours occupy compatible space. Keep complete native contours, their original coordinates and their weight-axis endpoints. Check the seam at both endpoints. There is no target-image fitting or guessed width, translation or stroke drawing. Competing local topologies in similarly fitting contexts are held. The numerical tolerances in the builder are screening choices for these three outline designs.
4. Freeze the candidate, then compare its Regular rendering with isolated source-labelled figures from the Unicode charts. If the target has a figure from the destination source, only that source can pass the target comparison. Otherwise, a different source can corroborate identity. In that case the regional claim remains an analogy. The chosen figure must have the same enclosed-space count and be closer than the shortlisted same-position alternatives. An absolute distance limit also applies. Unicode cautions that representative glyphs cannot settle every regional preference. [Unicode Han FAQ](https://www.unicode.org/faq/han_cjk.html)
5. Compare with the actual prior regional OTF inventory. Export only previously missing mappings. Replay each donor and corroborating host from the destination font, and compare the recovered contour coordinates, ends and on-curve flags against the compiled trial at both axis endpoints. Report existing mappings separately. The present supplements supply named defaults; they do not include inter-region language switching within one supplement face.

For example, the Japanese Sans drawing of **U+216BF 𡚿** takes 女 from 妕, checked against 姫. The Taiwan Sans drawing takes 女 from 姑, checked against 奾. Both use 心 from 伈, checked against 沁 in their respective font. The Taiwan source figure TF-2364 was consulted after assembly. It supplies whole-character evidence for the Taiwan edition and an identity comparison for the Japanese one. The Japanese regional treatment is inferred.

## What the evidence covers

Each region directory includes the donor report, the independent comparison results, the held-out controls and a compact source table for the distributed additions. The source table records the target, layout, individual donor and corroborating characters, selected contours, split coordinate, source chart/page, comparison result and previous mapping status. The [edition totals](EDITION-RESULTS.tsv) count a character once per family and region. The [source index for all 1,512 additions](ADDITION-SOURCES.tsv) lists each selected donor, the corroborating host and the independent whole-character comparison. Rows for the same code point appear together so editions can be compared directly.

The same comparison found [eight flags in earlier releases](EXISTING-DISAGREEMENTS.tsv). Repeating the comparisons at 96, 192 and 384 ppem, directly against each embedded regional chart glyph and the previous OTF, confirmed five discrepancies. The [0.109 correction fonts](https://github.com/c933103/cjkfont1/releases/tag/v0.109-local-corrections) repair those five using the recorded local hosts. Three differences disappeared at larger sizes, including both U+272D5 flags. The [visual comparison](regional-outline-comparison.png) places the previous drawings and corrections beside the two local host glyphs and the independent regional source. The [correction notes](correction-notes.md) identify the individual features and explain how to use the fonts.

The same-face source requirement holds independently for Sans, Serif and Sans Mono. Previously released HK-derived or shared-box reconstructions retain their historical status. The older builders can reproduce their versioned inventories. A new or changed cross-region Kai transfer cannot qualify through a matching Serif CID alone. KX needs evidence from its specified dictionary edition. The other modern styles need their own local stroke and layout evidence. The three archaic-looking designs and each seal tradition need period- and tradition-specific specimens or documented analogies. Those styles remain outside the implemented builder. The dedicated 8/10/12 px design research stays in the tracker.

## Reproduction and controls

The [release workflow](../../.github/workflows/publish-local-forms.yml) runs discovery, construction, independent chart comparisons, held-out controls and export from the pinned inputs for every destination. It uses the previous v0.103 Regular OTF archive for each style and the v0.107 Regular archive for HK Serif. The checks cover the 3,782 distinct targets already in the three growth inventories. Future candidates can be provided in a UTF-8 TSV named `targets.tsv` here with columns `target` (hexadecimal), `axis` and `components`. New identities are checked against the pinned IDS. Each new Unicode data revision needs matching targets and evidence.

Each of the 15 control sets excludes 250 existing native characters from the entire source pool before reconstruction. Only eligible controls are drawn. They are compared with their withheld native shape for enclosures and ink distance. The negative controls also attempt to inject a donor bearing a different region, style or component position. Per-character disagreements remain visible. These measurements do not establish a general accuracy percentage.
