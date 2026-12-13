# Round trips and glyph distinctions

**Full CCCII fidelity is unverified.** The tested converter is reversible on its own unmodified repertoire. It disagrees with other sources, ordinary normalization loses distinctions, and the original fonts do not render every pair separately. Keep the source edition and bytes alongside archival text. Preserve the original text separately from any normalized search key.

## CCCII conversion

I/O tests used the [pinned Encode-HanExtra UCM](../../tools/regional_sources.json) and a Perl encoder compiled from it. Each of the 46,089 positions was decoded and strictly re-encoded. In the other direction, all 46,089 distinct original Unicode strings also encoded and decoded exactly before normalization. The Python table inverse and compiled Perl converter produced the same totals.

| Stage between decoding and encoding | Exact bytes | Different bytes | Cannot encode |
| --- | ---: | ---: | ---: |
| Original text | 46,089 | 0 | 0 |
| NFC | 46,017 | 61 | 11 |
| NFKC | 45,946 | 91 | 52 |

All 72 NFC failures are Han compatibility ideographs. Of the 43,657 Han rows, 43,585 survive NFC. The tests use one source position at a time. Arbitrary adjacent characters, application edits and conversion between releases need separate checks.

### Independent evidence

[Unicode 18 kCCCII](https://www.unicode.org/reports/tr38/#kCCCII) refers to a 1987 publication. Its 19,696 distinct positions are an independent check, not a census of every CCCII edition. Of these, 307 are absent from the converter and 23 have a different Unicode output. Among the 19,366 positions with a matching value, one has two candidates. See the [331 positions for review](cccii-reference-review.tsv). Establish the applicable source chart before resolving a conflict.

| Position | Observation |
| --- | --- |
| `21317C` | The converter and HKIUG give 值 (U+503C). Unihan gives 値 (U+5024). Encoding 値 in this converter produces `4B317C`. |
| `2D305B` | Unihan lists 亾 and 兦. The converter chooses 兦 and encodes 亾 at `33305B`. |
| `2D3D22` | U+F928 normalizes to 廊 (U+5ECA), which re-encodes at `213D22`. The original TC Sans Regular uses different glyphs for the two raw inputs. |
| `394824` and `214824` | U+2F908 and 港 (U+6E2F) both shape to glyph 62467 in the original TC Sans Regular under zh-TW. Their raw bytes are reversible even though the display is identical. NFC also collapses the first position to the second. |

### Rendering and preservation experiment

The [shaping audit](cccii-shapes.tsv) tested all 72 compatibility forms against their base characters in the original HK and TC Sans, Sans Mono and Serif Regular collections. HarfBuzz shaped each separately in horizontal and upright vertical directions with zh-HK or zh-TW, without fallback. A pair was available when both sides produced one nonzero glyph. The six faces gave the same split in both directions.

| Result per face and direction | Pairs |
| --- | ---: |
| Different outline commands | 25 |
| Identical outline commands | 39 |
| At least one side unavailable | 8 |

A broader [layer comparison](cccii-layers.tsv) grouped Han entries with identical row and cell and first bytes differing by multiples of six, restricted to 0x21–0x68. These are candidate pairs, not authoritative equivalence classes. Of 6,365 pairs, Sans and Sans Mono showed 4,417 different command streams, 20 identical and 1,928 unavailable. Serif showed 4,415 different, 20 identical and 1,930 unavailable. The two screens overlap. Different commands need not produce visibly different drawings. Identical drawings may be intentional aliases. Only a source specimen can confirm the intended distinction.

**Experimental conversion.** Before NFC, the audit replaces the 72 compatibility ideographs with their exact [Unicode standardized variation sequences](https://www.unicode.org/Public/18.0.0/ucd/StandardizedVariants.txt). For example, U+F928 becomes U+5ECA U+FE00. A matching inverse recovered all 46,089 positions both individually and in two concatenated streams ordered by table row and source bytes. This requires a sequence-aware inverse and preservation of selectors. It is not the stock converter. The original TC faces explicitly map 0 of those 72 sequences and the HK faces map 3, all three matching the compatibility outlines. No release font has been modified.

## Other mappings

The [strict results](roundtrips.tsv) separate original-byte recovery from Unicode-string recovery. For example, 360 CP932 Han positions change on re-encoding even though all 6,716 distinct Unicode outputs survive a raw Unicode round trip. A deterministic encoder can choose one of several byte aliases.

| Tested input | Positions | Raw byte failures | Byte failures after NFC |
| --- | ---: | ---: | ---: |
| Big5 core Han | 13,053 | 0 | 2 |
| Big5-HKSCS two-byte Han | 17,576 | 2 | 16 |
| CP950 two-byte Han | 13,072 | 2 | 4 |
| GB 2312 two-byte Han | 6,763 | 0 | 0 |
| GBK two-byte Han | 20,923 | 0 | 9 |
| GB 18030 two-byte Han | 20,975 | 0 | 9 |
| EUC-KR two-byte Han | 4,888 | 0 | 268 |
| CP932 two-byte Han | 7,076 | 360 | 382 |
| EUC-JP two-byte Han | 6,356 | 0 | 0 |
| EUC-JP supplementary grid, all decoded positions | 6,067 | 1 | 1 |
| EUC-JIS-2004, both grids, all decoded positions | 11,233 | 0 | 78 |

These are specific CPython codec populations. They exclude GB 18030 four-byte coverage, arbitrary user assignments and other editions. The Big5-HKSCS result includes Big5 and cannot be read as a count of HKSCS-only errors.

The [library inverse check](library-inverses.tsv) tests for uniqueness in both directions without arbitrarily selecting a preferred code. **438 EACC ideograph positions share 214 outputs**. At least 224 original positions cannot be recovered by any single-valued inverse of this mapping. HKIUG has nine source codes with alternatives and 209 shared outputs. Its 22,785 rows include 22,339 unique in both directions. CNS Plane 15, CBETA and DWPI are one-to-one within the specific private mapping columns tested. Their overlapping private assignments still require a profile identifier.

No round-trip guarantee follows for TRON Code, MJ+, other national standards, fonts or repositories outside these tests. Require separate checks of original bytes, standardized sequences, intended outlines, editing and fallback for each target.

## Reproduction

From the project root use CPython 3.12, fontTools and system HarfBuzz. The two [conversion](../../tools/audit_roundtrips.py) and [shaping](../../tools/audit_cccii_shapes.py) scripts use the [regional](../../tools/regional_sources.json) and [Unihan](../../tools/unihan_sources.json) manifests and a pinned Unicode 18 standardized sequence file. Add `--offline` with a populated cache. Per-record errors and shape details are written locally. The source fonts are identified in the [PUA and IVS guide](../PUA-and-IVS.md#reproduce-the-counts).

```sh
python tools/audit_roundtrips.py build/roundtrips
python tools/audit_cccii_shapes.py build/roundtrips --offline
```

For the [independent compiled test](../../tools/check_cccii.pl), use Perl 5.40, enc2xs, make and a C compiler. Both test runtimes used Unicode 15.0 normalization data. Run the following after the conversion audit in a fresh directory under build.

```sh
mkdir build/cccii-probe
cd build/cccii-probe
cp ../roundtrips/cache/69eaecf4a9e443ceba025f38dbade3fe8424b6db cccii.ucm
enc2xs -M CCCIIProbe cccii.ucm
perl Makefile.PL
make
perl -Mblib ../../tools/check_cccii.pl
```
