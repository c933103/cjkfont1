# Preserving private-use and legacy text

Use the [standard coverage target](unicode-targets.md) first. A source position, a Unicode string and a reference drawing each answer a different question. A successful conversion can still lose a variant or select an incorrect regional glyph.

## What the mappings can recover

The [candidate audit](legacy-candidates.tsv) compares the [pinned tables](../../tools/regional_sources.json) with both target lists. Each count below describes the tested edition. It does not certify the entire standard.

| Input | Finding | Recommended treatment |
| --- | --- | --- |
| CCCII | 46,089 raw mappings fall inside the Unicode 18 target. NFC loses 72 byte round trips. The converter disagrees with some Unihan references. | Preserve original bytes, layer and table edition. For compatibility characters test the standardized sequence and the original glyph. Keep a separate normalized search key. |
| EACC and HKIUG | 442 EACC rows share outputs, including 438 ideograph positions. EACC also has 61 private rows. HKIUG has 446 rows with ambiguous input or shared output. | Decode under the specific library profile. Retain alternatives, local ID, original bytes and chosen mapping. Do not conflate EACC with CCCII. |
| CNS 11643 Plane 15 PUA file | 1,532 of 20,644 rows have matching draft T-source positions. The earlier stable cross-check found 1,531. The extra match is CNS 9-7C28, U+FFE80 to candidate U+2403D. | Compare dated charts before accepting any match. U+2403D already existed, so a new reference alone can change the assessment. The remaining 19,112 need other evidence. |
| CBETA | 16,609 of 31,667 gaiji rows supply a Unicode field in the stable target. 15,058 are blank. | Check the exact form against the source image, retain CB ID, and check later registrations. Keep normalized substitutes out of the archival text. The separate Sanskrit table needs its own comparison. |
| Japanese administrative DWPI | 8,703 of 9,175 active GJ rows list a base candidate. The other 472 do not. | A substitute base cannot establish identity. Use the exact MJ or GJ ID, edition and exemplars, including legacy 住基ネット and 戸籍 forms. Check registered IVS and SVS before private fallback. |

The draft adds no new candidate scalar in this particular comparison. Some source references have changed. See the [byte tests](roundtrips.md), [regional inventories](regional-targets.tsv), [Japanese scope](japanese-admin.md) and [TRON assessment](unicode-and-tron.md). All counts describe evidence for prioritizing review. A blank field does not prove a character is unencoded.

## How to support the text

1. **Direct standard text.** Decode bytes with a versioned converter. Prefer the exact assigned scalar, standardized sequence or registered IVS where glyph evidence permits. Verify each destination, including combining sequences and compatibility forms. Test Big5, CP950, HKSCS, MSCS, GB, KS, KPS, Vietnamese and JIS editions and vendor extensions independently. Even when a whole repertoire has Unicode representations, duplicate encodings may still need provenance.
2. **Shared Unicode mapping.** If language, historical feature or named face selects the correct glyph, preserve that selection in rich text. Retain a source record for plain-text export whenever several originals share an output. A font cannot reconstruct which input was intended from a collapsed string.
3. **Existing PUA.** Read the document with its known profile. For unchanged text offer an explicitly selected compatibility face per conflicting mapping. For mixed sources bind profiles per span or convert with retained originals. Never infer the profile from a private scalar alone. Keep the [Marks v1 assignments](../PUA-and-IVS.md) isolated.
4. **Unencoded or unresolved identity.** Preserve the edition, raw bytes or ID, original character string, reference image and mapping decision. For TRON also preserve the implementation and plane, for dictionaries retain volume, entry and primes. Use an identified glyph or image in archival rendering until a mapping is verified. Consider a new private assignment only if standard selection and source-specific import cannot express a verified distinction. Check all known profiles for collisions, document scope and migration, and leave ambiguous imports unresolved.

The audit found **2,470 distinct conflicting private values**. CNS15 and CBETA overlap at 2,156 values, including U+F0001 for CNS 19-2122 and CB00001. CBETA Sanskrit and DWPI overlap at 314, including U+10504D for SD-B04D and GJ001180. A single global cmap cannot implement both meanings. These comparisons cannot prove a private value is free in every circulated font. No new private codes are assigned here.

For each conversion test raw bytes → text → original bytes, then repeat after NFC and NFKC. Compare against the source glyph independently in both directions of writing. Record whether recovery works from text alone, needs the source record, or remains unverified. Preserve unmapped input and error locations. Report disagreement instead of choosing the first reverse mapping.

Run the [inventory commands](unicode-targets.md#reproduce-the-inventories) to generate `legacy-review.tsv` and `private-conflicts.tsv` locally. In the summary, private and ambiguous flags overlap other columns. The last four columns partition input rows by candidate scalar membership. The test uses the catalogue Unicode field for CBETA, a position match for CNS and the substitute base for DWPI. It does not search for a substitute for every unresolved record.
