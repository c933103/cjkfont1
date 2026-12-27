# CJKFont1 Compact Sans Regular

This experimental font combines Unicode 0.111 Sans Regular Parts 1 and 2
in each standalone OpenType face. Select JP, KR, SC, TC, HK, KX or MO.
Use SC for simplified Chinese in Singapore and Malaysia. HK, TC and SC
each offer both punctuation defaults. JP, KR, KX and MO retain conventional
punctuation without the private marks. There is no runtime companion app.

## Installation

[Download one of the seven regional ZIPs](https://github.com/c933103/cjkfont1/releases/tag/v0.111-compact-preview1). The [release checks](https://github.com/c933103/cjkfont1/actions/runs/52113995670) cover ten OTFs.

Extract the ZIP and install the OTF files you want. Either default works
on its own. The family names are separate from the multipart releases.

| Installed family (HK example) | Effect |
| --- | --- |
| CJKFont1 Compact Sans HK | Ordinary punctuation. Explicit selector pairs enable marks. |
| CJKFont1 Compact Sans HK Name and Title Mark | Bare delimiters activate marks. Explicit overrides are available. |

The second family is the file ending in `-NTM.otf`. Try the lines below
in a single style using the same font throughout.

```text
＿司馬遷＿　《史記》
＿李㐀𠀀𰀀白＿　《三國志》
《史記〈李斯列傳〉》
＿李白＿與＿杜甫＿
```

For either default, U+FF3F with VS1 opens a name, VS2 closes it, and
VS3 keeps a literal underscore. On U+300A/B and U+3008/9, VS1 requests
waves and VS2 retains visible brackets. These are project-specific pairs.

## Scope and limits

- All 45,170 distinct base mappings of Parts 1 and 2 fit together. The
  example build additionally imports U+20000 and U+30000 from Parts 3 and
  4 to exercise the original four-part case. These two test characters
  do not stand for the entire supplementary repertoire. Keep the original
  multipart families for full coverage.
- Each face retains the original variation sequences. HK, TC and SC
  add the eleven Marks v2 pairs. KX and MO use the default language system.
  The other editions also keep their own regional language system. Switch font families to change regions. Imported
  donor outlines are rebuilt as unhinted CFF paths. Small-size rasterization
  may differ from the original.
- The font prevents a fallback boundary when the whole text is covered
  and the application shapes it together. It cannot transfer OpenType
  state between separate buffers. Weight, italic, size, script, fallback,
  line layout or other style edits that split the span can leave visible
  delimiters. The mark lookups cover full-em cells. Use an application
  that applies the font's default OpenType features.
- Verification covers HarfBuzz and OpenType Sanitizer. Windows, macOS, mobile and office suite behaviour remain
  unverified. This preview does not replace the full release.

## Rebuild in the repository

Use Python 3.12, fonttools 4.61.1, uharfbuzz 0.57.0 and opentype-sanitizer
9.2.0. In `work/marks-v2`, point SOURCE at the extracted
[CJKFont1 Unicode 0.111 Sans Regular](https://github.com/c933103/cjkfont1/releases/download/v0.111-unicode/CJKFont1-Unicode-0.111-Sans-Regular.zip)
directory containing the two original TTCs. The builder checks both hashes.

```sh
python build_compact.py "$SOURCE" out --extra '𠀀𰀀'
python verify_compact.py "$SOURCE" out --extra '𠀀𰀀'
```

Supply the same literal extra characters to both commands. Use a separate
output directory for each build. Unsupported or over-budget requests fail
instead of silently truncating the repertoire. The verifier checks the
serialized fonts, including original mapping metrics and ink bounds,
the exact variation pair set, explicit marks, bare defaults, forced literals,
nested titles, 8,193-cell spans and negative controls with independent buffers.

Distribution retains the source licence and notice files. See NOTICE.txt,
Sans-LICENSE.txt and the other bundled notices.
