# How Korean coding fonts fit Hangul

[Release plan](release-matrix.md#width-choices) · [Prose defaults](regional-spacing.md#ordinary-text-defaults) · [Raw measurements](../korean-mono.tsv) · [Probe](../../../tools/korean_mono_probe.py)

**Use one narrow cell for a space and two for every ordinary Hangul block in Sans Mono.** All ten Korean reference files measured here do this. D2Coding and Galmuri Mono also give their mapped Hanja two cells. The CJKFont1 0.113 Sans Mono placeholder gives each block 1.84 cells. The [development build](widths.md#hangul-in-sans-mono) adds 40 units on each side and keeps the original drawing. The [ordinary text editions](regional-spacing.md#hangul-and-word-spaces) retain their own rhythm.

## Reference measurements

The advances below are in each file's own units. Each row covers all 95 printable ASCII characters including U+0020 and all 11,172 modern Hangul syllables. The Hanja counts give the number of mapped code points in U+4E00–9FFF plus U+F900–FAFF. A dash means that the font itself lacks a mapping in the tested ranges. No fallback was allowed.

| Korean reference | Files | Units/em | ASCII including space | Hangul | Hanja | Hanja mappings |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| D2Coding 1.3.2 and 1.4.0, Regular and Bold | 4 | 1,000 | 500 | 1,000 | 1,000 | 4,620 + 268 |
| Nanum Gothic Coding 2.5, Regular and Bold | 2 | 1,000 | 500 | 1,000 | — | 0 |
| Galmuri Mono 7, version 2.40.4 | 1 | 800 | 400 | 800 | 800 | 6,360 + 285 |
| Galmuri Mono 9, version 2.40.4 | 1 | 1,000 | 500 | 1,000 | 1,000 | 6,375 + 300 |
| Galmuri Mono 11, version 2.40.4 | 1 | 1,200 | 600 | 1,200 | 1,200 | 6,477 + 300 |
| NeoDunggeunmo Code 1.601 | 1 | 1,024 | 512 | 1,024 | — | 0 |

[Naver's D2Coding notes](https://github.com/naver/d2-coding-font#readme) specify this exact ratio and explain the Hanja coverage. The [Nanum Gothic Coding release notes](https://github.com/naver/nanumfont/releases) discuss a practical design problem. Early forms looked loose in Korean and tight in English. The designers kept the 500/1,000 advances and changed the Latin height. They also addressed spacing at odd point sizes. These are useful precedents for testing our own drawings.

| Text | D2Coding and Galmuri Mono, normalised to 1,000/em | CJKFont1 Sans Mono KR 0.113 | Redesigned Sans Mono target |
| --- | ---: | ---: | ---: |
| `대학 도서관` | 5,500 | 5,100 | 5,500 |
| `大學 圖書館` | 5,500 | 5,500 | 5,500 |
| `대한민국은 민주공화국이다.` | 13,000 | 12,040 | 13,000 |
| `大韓民國은 民主共和國이다.` | 13,000 | 12,760 | 13,000 |

All four families measure 5,500 for the first Hangul example after normalization. Equal-length substitutions within Korean text keep the same column when both scripts have a two-cell advance. A translational equivalent with different wording or no space can still have a different length.

**Drawing width is independent of advance.** In Regular, median horizontal Hangul bounding-box widths per 1,000 units are 798 in CJKFont1 Mono 0.113 preview 2, 820 in D2Coding and 823 in Nanum Gothic Coding. The adopted padding leaves 202 units of median total blank space in Regular. Scaling them all by 1,000/920 would yield about 867 units of ink and alter stroke proportions. Review vowel and final-consonant structures in context. Redraw a specific form only if the padded version has a visible defect.

All ten files assign one em to each of `。 ， 、 ．`. Their other scripts vary. D2Coding gives Ω and Ж one cell each. Nanum Gothic Coding gives Ω one and Ж two. Verify the [project's own narrow and ambiguous-width policy](widths.md#strict-sans-mono-release-goal) separately. None of the ten has native `vmtx` metrics. These findings support a horizontal grid. They cannot establish vertical punctuation or word spacing.

## Reproduce

Download the original files into one directory, keeping their filenames.

- [D2Coding 1.3.2](https://github.com/naver/d2-coding-font/releases/download/VER1.3.2/D2Coding-Ver1.3.2-20180524.zip) and [1.4.0](https://github.com/naver/d2-coding-font/releases/download/VER1.4.0/D2Coding-Ver1.4.0-20261003.zip), standard non-ligature TTFs
- [Nanum Gothic Coding 2.5](https://github.com/naver/nanumfont/releases/download/VER2.5/NanumGothicCoding-2.5.zip)
- [Galmuri 2.40.4](https://github.com/quiple/galmuri/releases/download/v2.40.4/Galmuri-v2.40.4.zip), Mono TTFs
- [NeoDunggeunmo Code 1.601](https://github.com/neodgm/neodgm/releases/download/v1.601/neodgm_code.ttf)
- Both [0.113 preview 2](https://github.com/c933103/cjkfont1/releases/tag/v0.113-ntm-preview2) conventional Sans ZIPs at Regular and Bold

Run from the repository root with Python, fontTools and uharfbuzz (measured with 0.57.0, HarfBuzz 15). The script checks the seven archive or font SHA-256 digests. The two CJKFont1 comparison rows use KR Mono Part 1, which contains these samples. Their mapping counts cover that part only. The external fonts were measured directly with no redistribution.

```sh
python tools/korean_mono_probe.py archives work/reports/korean-mono.tsv
python tools/test_future_targets.py
```

The width columns record unique nominal horizontal advances. The last four text measurements use explicit Korean shaping. The ink statistic uses glyph extents for every modern Hangul syllable, with no pixel hinting. The syllable and Hanja counts are code points. Multiple inputs may select the same outline. For the mixed-script sample, see the [constitutional text](https://db.history.go.kr/item/cons/level.do?levelId=cons_010_0020_0020_0090).
