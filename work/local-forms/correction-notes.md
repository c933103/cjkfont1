# Regional outline corrections

The correction fonts cover five existing regional mappings in four editions. Select the Local Corrections family for the relevant style and region ahead of the earlier CJKFont1 family in the application's font fallback list. The earlier family continues to supply the surrounding text. Choose one outline format for installation. The separate [v0.108 release](https://github.com/c933103/cjkfont1/releases/tag/v0.108-local-forms) supplies 1,512 additional regional mappings.

| Edition | Character | Corrected feature | Destination source |
|---|---|---|---|
| JP Sans and JP Sans Mono | 𨍆 U+28346 | The middle stroke meets both walls in the lower part of 昌. | JMJ-050584 |
| SC Sans Mono | 𦈏 U+2620F and 𱗃 U+315C3 | The left edge of 氏 connects the upper and middle strokes of the right component. | GU-2620F and GDM-00853 |
| TC Sans Mono | 𤠺 U+2483A | The upper field of 畢 ends above the lower cross strokes. Local 彃 and 嗶 show this treatment. | T5-473A |

The corrective drawings use the same four-host method as v0.108. The distinguishing feature was checked against the destination-region whole-character figure and the actual v0.103 Regular OTF. All five discrepancies persisted at 96, 192 and 384 ppem across three ink thresholds. The reconstructed glyphs also retained the expected number of enclosures at 384 ppem in steps of 25 along the upstream weight axis. Other flags for SC and TC Sans U+272D5 and SC Sans Mono U+247F9 disappeared at high resolution, so those mappings retain their existing drawings.

Each edition with a correction includes the four host records, named static OTF parts, an OFF5 face per distributed weight, variable TrueType and CFF2, and font collections. JP Sans also includes its Android variable collection and WOFF2. The numerical comparisons for all eight flags, including the three that cleared, appear in the corresponding edition directories.
