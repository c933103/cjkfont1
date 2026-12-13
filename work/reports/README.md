# Repertoire audit

Start with the [Unicode, IVS and regional targets](unicode-targets.md) and the [assessment of private and legacy text](legacy-text.md). The release counts below retain their original denominators.

The [regional and library audit](regional-ideographs.md) tracks source positions that share Unicode mappings, competing interpretations of the same bytes and overlapping private-use assignments. See the [target inventories](regional-targets.tsv) and [mapping counts](regional-mappings.tsv).

The [Japanese administrative coverage report](japanese-admin.md) separates the modern MJ+ target from 住基ネット and 戸籍 compatibility. It includes the [target inventories](japanese-admin-targets.tsv) and [original JP Regular measurements](japanese-admin-regular.tsv).

The direct character totals below cannot establish coverage of a variation sequence or a private mapping. See [PUA and IVS support](../PUA-and-IVS.md) for per-region sequence counts in the original Regular collections, the MJ comparison and experimental PUA assignments.

[Unicode 18 coverage by face and repertoire](v0.102-repertoires.tsv) counts direct character mappings in the [v0.102 downloads](https://github.com/c933103/cjkfont1/releases/tag/v0.102). The union covers 30,408 of 102,999 Han characters. The subset intended for basic East Asian use gives a different measure of how much ordinary text a face can support.

| Face | IRG IICore mapped | Of 9,810 |
|---|---:|---:|
| HK Serif, KX Sans, KX Serif, each | 9,810 | 100% |
| HK Pixel 8, 10 and 12 px, each | 219 | 2.23% |
| HK Kai | 109 | 1.11% |
| TC Kai | 100 | 1.02% |
| SC Kai | 94 | 0.96% |
| JP Kai and KR Kai, each | 84 | 0.86% |
| KX Kai | 18 | 0.18% |

The union covers all 39 CJK strokes, 16 ideographic description characters in their named block, 214 Kangxi radicals and 115 characters in the CJK Radicals Supplement. The separate ideographic subtraction character U+31EF belongs to the CJK Strokes block. No listed face maps an assigned character in the Tangut, Tangut Components, Khitan Small Script, Nushu, Jurchen, Jurchen Radicals or Seal blocks, or the Tangut supplement blocks. Selecting an ordinary Han character in a historical style is a separate design goal.

Counts in different rows can overlap. A character can belong to IICore and also be a unified ideograph. A nominal mapping in KX can still be awaiting historical review. For the source scans and confirmed counts, see the [drawing record](../coverage/README.md).

Run [release_repertoires.py](../../tools/release_repertoires.py) with the extracted Compatibility OTF folder, the Pixel OFF5 folder, the [Unicode 18 UCD files](https://www.unicode.org/Public/18.0.0/ucd/) and the Unihan_IRGSources.txt member of the [Unihan archive](https://www.unicode.org/Public/18.0.0/ucd/Unihan.zip). The script checks the input data hashes and reads the actual fonts with HarfBuzz. The [Unihan documentation](https://www.unicode.org/reports/tr38/#kIICore) defines IICore.
