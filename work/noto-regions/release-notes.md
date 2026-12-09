This development release expands the five original Noto regional defaults (JP, KR, SC, TC and HK) in Sans, Serif and Sans Mono. For each region it includes seven static Sans weights, seven Serif weights, both Mono weights and the corresponding variable families.

* Choose the archive for your family and weight. The OFF5 directory has five complete single-face fonts for engines with 24-bit glyph support. The OTF directory has named parts for conventional OpenType engines. SubsetOTF has the regional subsets.
* A per-weight .ttc.xz contains the named parts in one installable collection after decompression. SuperOTC combines the weights. The combined Sans-and-Mono collections cover Regular and Bold.
* The variable archives contain CFF2 and TrueType regional parts, regional subsets and both variable collection formats. The proportional families also include Google Fonts-style TTF and regional Android TTC/WOFF2.
* COVERAGE.csv reports the measured repertoire for every family, region and weight, against both the clone and the prior release. The final row counts each Unicode character once. ADDED-HAN.tsv identifies additions by region. MISSING-HAN.csv gives the remaining ranges. Glyph-proofs.pdf includes side-by-side examples with differing regional outlines.

The added outlines use components of this fork's Noto sources. Their structure and raster agreement were screened against an independent witness. Regional standards attestation and individual glyph review remain open. The target is 102,999 Han characters per applicable face.

[KX, Kai and the individually drawn 8, 10 and 12 px Pixel editions](https://github.com/c933103/cjkfont1/releases/tag/v0.102) and the [project tracker](https://github.com/c933103/cjkfont1/issues/1) are also available.
