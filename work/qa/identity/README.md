# Character correctness

A correctly sized and positioned component can still be the wrong component. Different characters can have the same bounding box, a similar amount of ink, and distinct but incorrect bitmaps. Count evidence separately for the Unicode mapping, the structure, identifying strokes in the finished drawing, regional selection, and historical attestation.

## Actual release findings

**Hong Kong Pixel 8.** The three-mark water radical 氵 loses the separation between its second and third marks in 37 released v0.102 drawings, including 汀 (U+6C40). Each has just two connected ink groups on its left. The 10 and 12 px glyphs have three. This compromises an identifying feature shared by all 37 characters. The water and ice bitmaps still differ at 8 px, so the earlier duplicate-bitmap check passed.

![Water-radical detail in the released and corrected 8 px glyph](water-8px.svg)

The revised 8 px component leaves an empty row between each mark and keeps the rising final stroke. Rebuilding changes precisely the 37 affected native glyphs. The comparison treats diagonal neighbours as connected so a diagonal stroke counts as one mark. This rule applies to the dedicated HK pixel design. Its application to handwriting or historical styles would require different evidence. [Affected characters](v0.102-pixel-findings.tsv) · [Candidate results](pixel-candidate.json)

The pixel test reads the native BDF glyph mapped to each code point in the actual archive. It checks the water/ice distinction, bar-length ordering for 土/士, 未/末 and 吉/𠮷, enclosed spaces for 口/日/目 and the 田 group, and the direction in which the vertical projects in 甲/由/申. It runs applicable tests on isolated characters and on components in context. It covers 144 distinct glyphs and 162 individual features per size. Uncovered characters or untested features remain unverified for identity. The bitmap builder also decodes its TrueType strikes and compares each cell with its source.

**Sans, Serif and Sans Mono.** For all 3,372 v0.103 addition recipes, the target and both positional donors agree with the pinned BabelStone descriptions. A comparison against CJKVI/CHISE found 2,399 sole literal matches, three matches among alternatives, 176 differing descriptions and 794 unlisted targets. For example, two databases can write the left-hand ox component as 牜 and 牛. A different spelling or a missing record alone does not establish a faulty drawing. Sources may also share antecedents. A recipe match cannot by itself show that the contours extracted from the donor preserve the required strokes. [Structure counts](v0.103-structures.json) · [BabelStone source and caveats](https://www.babelstone.co.uk/CJK/IDS.TXT) · [Pinned CJKVI data](https://github.com/cjkvi/cjkvi-ids/blob/86b4d16159f0079437870408f0ca186e529015db/ids.txt)

The separate outline test actually renders selected v0.103 Regular OTFs. For 45 characters with supported component signatures, it counts white enclosures on each side of the composition, using a placement boundary derived from the reference boxes. All 416 applicable family–region instances matched at both 192 and 384 ppem. This detects missing or extra internal bars and reversals between components with different expected counts. A replacement with the same count can still evade it. [Rendered results](v0.103-outline-counters.json)

## Regional and historical claims

A successful diagnostic supports only the features and regional forms it exercises. A Unicode code point selects a character. Verifying its national form also needs evidence for the distinguishing glyph feature and a shaping test for the default face, language substitution, variation sequence or vertical form being claimed. The BabelStone IDS file itself documents differences between regions even when the IDS is shared. A missing region annotation leaves evidence open. [Unicode Han FAQ](https://www.unicode.org/faq/han_cjk.html) · [Unihan sources](https://www.unicode.org/reports/tr38/) · [Ideographic Variation Database](https://www.unicode.org/ivd/)

Kangxi and each seal tradition need sources for their claimed place and period. A component rule can support a labelled reconstruction across many characters. A directly attested whole glyph requires a corresponding specimen. The modern outline and bitmap results above make no historical attestation claim.

The [identity workflow](../../../.github/workflows/glyph-identity.yml) collects discrepancy rows, regression controls and rebuilt candidate fonts. The regional publisher checks target and donor structure; the coverage publisher checks identifying marks in newly exported native pixel archives. The published v0.102 archive remains the reproduction input for its historical audit.
