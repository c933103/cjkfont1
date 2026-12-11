# Comparison with the Hong Kong Character Set Project

This comparison uses the actual Regular OTF parts downloaded from [v0.107](https://github.com/c933103/cjkfont1/releases/tag/v0.107-hk-serif). It covers all 92 earlier additions and all 428 new additions. The [per-character results](hkcs-outline-evidence.tsv) include the available composition evidence, the reference glyph address, its rendered SVG digest and the test results.

The Hong Kong Character Set Project (HKCS, 香港民間字集) catalogs Ming-style drawings. Its traditional-orthography edition makes editorial decisions about canonical forms, and its independently named Hong Kong Song edition is listed separately. An HKCS figure is evidence of another fontmaker's treatment of that exact character. Its presence cannot by itself establish the government's Hong Kong Song form. [HKCS editions](https://github.com/hfhchan/hkcs/blob/master/README.md) · [HKCS decomposition policy](https://github.com/hfhchan/ids/blob/0a25893fe8ddc56beae72eeebd988a2f20aaf7e0/README.md)

| Evidence from HKCS | Earlier 92 | New 428 |
| --- | ---: | ---: |
| An IDS entry was found in the 2024-01-12 release | 38 | 146 |
| The recorded IDS matches exactly | 33 | 143 |
| A named whole-character drawing uses the two expected operands in order | 29 | 123 |
| The finished HK Serif glyph has the same number of enclosed spaces as that drawing | 26 of 29 | 111 of 123 |
| Another drawn character with a shared positional component was available as a comparator | 29 of 29 | 111 of 123 |
| The intended HKCS drawing was closer than every such comparator | 29 of 29 | 108 of 111 |
| Both enclosure and comparator checks passed | 26 of 29 | 97 of 111 |

For example, U+2BA52 (口 and 巾) in the earlier batch and U+2CD52 (魚 and 車) in the new batch have identifiable whole-character references. U+256B7 has a record containing an explicit unknown-glyph marker, so it supplies no whole-character corroboration. The component evidence from Hong Kong's printed Song table remains relevant for this character. [HKCS U+2BA52](https://glyphwiki.org/wiki/hkcs_m2ba52) · [HKCS U+2CD52](https://glyphwiki.org/wiki/hkcs_m2cd52) · [HKCS U+256B7](https://glyphwiki.org/wiki/hkcs_m256b7)

## Method

The comparison script reads the current GlyphWiki dump and the HKCS IDS release. It requires an exact related code point and two directly named component references in the expected order. It excludes missing entries, editorial symbols, explicit placeholders and unresolved construction methods from the whole-image comparison. It renders the public SVG for each qualifying drawing and compares it with the installed outline rendered unhinted at 96 ppem. Distances use the same normalised ink bounds and symmetric mean distance as the Unicode chart comparison. For each drawing, this check tests every qualifying HKCS comparison figure in the two cohorts that shares an ordered component. A blank margin denotes an empty comparison set.

The [script](hkcs_outline_evidence.py) accepts the extracted GlyphWiki dump, the HKCS IDS text, an SVG cache directory, the output TSV and the paths to the Regular OTF parts. Source data can be verified against these hashes.

| Input | SHA-256 |
| --- | --- |
| v0.107 Regular archive | `e814fb53efe60163c14f095be9e3d15e9b5880895bffed062c80a016f61c42d6` |
| GlyphWiki dump archive | `0606cba381db2ec37d425e513a73eeba9c3e92d98320230ccbc9d0ac10fc617c` |
| Extracted dump_newest_only.txt | `872cfe5e2f5fb8d4fce6673f46a4abdbcd45d5b41aadd783cf699dda26634e61` |
| HKCS IDS 2024-01-12 | `7466c8bd9151f1db5ef247fcbf84d7de4b36a6ec741e793c54972aa3dcbc0af4` |

[GlyphWiki dump](https://glyphwiki.org/dump.tar.gz) · [Pinned HKCS IDS](https://github.com/hfhchan/ids/blob/0a25893fe8ddc56beae72eeebd988a2f20aaf7e0/release/ids-20240112.txt)
