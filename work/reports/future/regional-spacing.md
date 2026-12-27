# Korean, Chinese and Japanese spacing

[Release matrix](release-matrix.md#width-choices) · [Strict Sans Mono goal](widths.md#strict-sans-mono-release-goal) · [Run measurements](../spacing-runs-0113.tsv) · [Punctuation measurements](../punctuation-0113.tsv)

**Decision and scope.** The strict grid is a release goal. The text recommendations below remain open for review. All measurements use unmodified [0.113 preview 2](https://github.com/c933103/cjkfont1/releases/tag/v0.113-ntm-preview2) files. A full em is 1,000 units. Advance means the space a glyph occupies along the line. Ink can move inside that space without changing line length.

![The same KR Han form with corner or centred marks, a language change that also changes the Han form, and the effect of one Korean word space](regional-spacing.svg)

## Hangul and word spaces

The [Source Han Sans maintainers](https://github.com/adobe-fonts/source-han-sans/issues/139) attribute the 92% advance to the Korean designer. Korean spaces and Western punctuation make a square grid less necessary for typical prose. The [Noto CJK discussion](https://github.com/notofonts/noto-cjk/issues/129#issuecomment-393867240) explains why centring the existing glyph by shifting it 40 units in a 1,000-unit frame changes the spacing. Neither account gives a formula that compensates for the number of spaces. The 92% choice applies to this Sans design.

| KR, Regular | Hangul block | Hanja | U+0020 | ASCII `,` or `.` | `。` `，` `、` `．` |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sans | 920 | 1,000 | 280 | 279 | 1,000 |
| Serif | 966 | 1,000 | 310 | 331 | 1,000 |
| Sans Mono, inherited | 920 | 1,000 | 500 | 500 | 1,000 |
| Strict grid target | 1,000 | 1,000 | 500 | 500 | 1,000 |

All 11,172 modern syllables have the indicated horizontal advance in all 66 selections, including Bold. The vertical advance is 1,000 throughout. Decomposed modern jamo reproduced the syllable glyph IDs, offsets and inline advances in both directions. The historical cluster U+112B U+1161 U+11A8 has the same horizontal total as one modern syllable. Other historical combinations and tone marks still need review.

For the measured Sans Regular examples the horizontal total is `920 × Hangul blocks + 1,000 × Hanja + 280 × word spaces + punctuation`. Each Hangul block saves 80 units relative to full-em setting. One word space uses the savings from 3.5 blocks. Switching a word to Hanja keeps the space and removes the saving for that word.

| Controlled comparison | Sans Regular | Serif Regular | Inherited Mono | Strict target |
| --- | ---: | ---: | ---: | ---: |
| `대학 도서관`, five Hangul blocks and a space | 4,880 | 5,140 | 5,100 | 5,500 |
| `大學 圖書館`, same boundary in Korean | 5,280 | 5,310 | 5,500 | 5,500 |
| `大學圖書館`, unspaced Chinese | 5,000 | 5,000 | 5,000 | 5,000 |

For a sentence meaning “The student goes to school”, Sans Regular gives 8,199 for `학생이 학교에 간다.` and 8,519 for `學生이 學校에 간다.`. The two spaces account for 560 units in both. Chinese `學生去學校。` uses 6,000 and Japanese `学生は学校へ行く。` uses 9,000. These are constructed examples. Translation changes the number of letters, grammatical particles and punctuation as well as the spacing. Equal line length across languages would be an unreliable design objective.

**Recommended trials.** Keep 920 in Sans prose and 966 in Serif prose as controls. Compare them with a redrawn 1,000-unit block in Hanja-heavy passages and tabular text. For the strict grid, two Hangul blocks must occupy exactly the same columns as two Hanja. Preserve the space as a separate cell. Test within-word rhythm, line count and mixed-script transitions independently.

## Korean text, Hanja and Hanmun

[KLREQ §§4.1.2.2, 6.1.1–2 and 7.3.1](https://www.w3.org/TR/klreq/?lang=en) describe default horizontal `,` and `.`, also list `，` and `．` horizontally, and give `、` and `。` as the vertical defaults. Its punctuation figure places the marks toward the left with adjustable space. Its zero inter-character spacing means no extra tracking. Typed word spaces remain. The [revised Korean punctuation rules](https://korean.go.kr/kornorms/m/m_regltn.do) address horizontal writing. These sources supply no percentage of Hanja at which a font should switch punctuation.

| Reading context | Evidence | Proposed treatment |
| --- | --- | --- |
| Modern Korean with many Hanja | The [1987 Constitution, articles 1 and 4](https://db.history.go.kr/item/cons/level.do?levelId=cons_010_0020_0020_0090) uses `大韓民國은 民主共和國이다.` and ASCII commas elsewhere. Article 1(1) has nine Hanja, three Hangul blocks and one internal space. | Use Korean forms for the Korean run. Retain its grammatical spaces and typed punctuation. That sentence measures 12,319 in Sans Regular, against 11,599 in all Hangul. |
| Korean editing of Classical Chinese (Hanmun) | The [digital Annals of the Joseon Dynasty](https://sillok.history.go.kr/popup/viewer.do?id=kaa_000) have `號松軒, 全州大姓也。`, including a space after the ASCII comma. The digital edition also has a space before the next sentence. | Preserve this combination and the source's breaks. Check the requested historical forms separately from punctuation placement. This is evidence of a digital editorial practice. It cannot establish the punctuation of an original woodblock. |
| An explicitly Chinese or Japanese passage in Korean text | The document may identify the passage by language or edition. | Use that run's requested forms and layout. Keep the surrounding Korean language and spacing. Avoid guessing from the ratio of Han to Hangul. |

In KR Sans Regular, `漢.字`, `漢. 字`, `漢。字` and `漢。 字` measure 2,279, 2,559, 3,000 and 3,280 respectively. A full-em stop plus a typed space can leave a large visible gap. Preserve the input. Test an optional layout adjustment to the stop’s trailing blank in such contexts, independently of the word space. Keep strict-grid advances intact.

## What the four explicit marks do

The probe tests `。` U+3002, `，` U+FF0C, `、` U+3001 and `．` U+FF0E individually between two characters. Each takes **1,000 units** in both directions, with and without the two standard selectors. The table gives measured defaults in the preview. The names in parentheses are shaping languages.

| Face and context | Horizontal | Vertical |
| --- | --- | --- |
| KR (`ko` with Hangul or Hanja, `ko-Hani` with Hanja) | Lower left | Upper right |
| JP (`ja`) | Lower left | Upper right |
| SC (`zh-CN`, `zh-SG`, `zh-MY`) | Lower left | Upper right |
| HK (`zh-HK`), MO (`zh-MO`), TC (`zh-TW`) | Centred | Centred |
| KX (`und`) | Centred | Centred |
| KR face with `lzh`, `lzh-KR` or `zh-TW` in this HarfBuzz version | Centred | Centred |

[Unicode 18 standardized variations](https://www.unicode.org/Public/18.0.0/ucd/StandardizedVariants.txt) explicitly request corner placement with **U+FE00** and centred placement with **U+FE01** after each of the four bases. They worked in all 1,920 selector cases across the tested contexts and directions, alongside 960 unselected cases. These eight pairs are independent of the project's private name and title marks. Preserve them when applying localized or vertical forms.

**The language tag has a second effect.** In the KR Sans Regular face, `ko` and `ko-Hani` select glyph 33034 for 漢. `lzh-KR` selects 10551, the result also obtained with `zh-TW`. The drawing differs in the specimen. To request centred punctuation while retaining Korean Hanja, keep the Korean run and apply FE01 to the mark. When the language really is Literary Chinese, retain the document language and provide an independent choice of Korean glyph tradition. Test that choice in the application. Using a region subtag alone did not preserve the Korean glyph here.

## Chinese text

[CLREQ §§5.1 and 6.3.2](https://www.w3.org/TR/clreq/) separates regional placement from spacing adjustments. `。` ends a sentence, `，` marks a pause and `、` separates items in a list. Preserve those distinctions and a full-em isolated advance. Test the combination of adjacent marks, opening and closing brackets, and line edges before enabling any automatic compression.

| Edition | Evidence and recommendation for review |
| --- | --- |
| TC | The [punctuation handbook](https://class.tn.edu.tw/modules/tad_web/page.php?PageID=9745&WebID=6768) and CLREQ support centred marks. Many Taiwan publications leave advances alone. Keep that baseline and test optional compression separately. |
| HK | Centred marks are common. CLREQ also reports frequent contextual width adjustment in Hong Kong. The [government writing guide, §14](https://www.csb.gov.hk/english/publications_stat/publication/files/general_principles_3ed.pdf#page=17) refers to mainland usage guidance. Preserve explicit alternatives. Test centred compression independently of TC. |
| MO | The [Macau primary Chinese curriculum, printed p. 2](https://www.dsej.gov.mo/crdc/guide/data/primary/Chinese1_guide_c.pdf#page=5) shows centred stops and commas. Retain the MO centred baseline and review local compression separately. |
| SC | [GB/T 15834–2011 §5](https://www.moe.gov.cn/ewebeditor/uploadfile/2015/01/13/20150113091548267.pdf) describes corner positions for these Chinese pause and stop marks. Test adjacent marks and line ends in both directions. |
| SG and MY using SC | The [Singapore 2024 primary syllabus, printed p. 10](https://www.moe.gov.sg/-/media/files/primary/cl-syllabus-pri-2024.pdf#page=12) and [Malaysian Year 6 curriculum, printed p. 1](https://skorminda.com/wp-content/uploads/2020/07/DSKP-KSSR-Bahasa-Cina-SJK-Tahun-6.pdf#page=11) show lower-left stops and commas. These horizontal specimens support the SC trial. Local vertical practice and compression need separate evidence. |

A centred dot has space on both sides. Removing its right half mechanically can place the ink against the next glyph. Compare inward repositioning and spacing on both sides with the one-sided adjustment used for corner forms. Check marked and conventional editions, including lines containing explicit selector overrides.

## Japanese text and kana in other regions

[JLREQ figures 5, 9 and 10](https://www.w3.org/TR/jlreq/) describe solid setting for ordinary Japanese prose and tighter settings in contexts such as headings. Figures 57–59 discuss punctuation combinations, including `、。`, `，。` and `，．` in horizontal text. The [2022 public-writing guidance, I.5(1)](https://www.bunka.go.jp/seisaku/bunkashingikai/kokugo/hokoku/pdf/93650001_02.pdf#page=6) prefers `、` and `。` and permits `，` horizontally, consistently within a document. Its scope is government writing.

**Spacing depends on the neighbours.** JLREQ figure 69 removes the usual half-em gap inside `。」` and normally retains a half-em between `」「`. In `漢。」「字` this gives an illustrative 4,000 units before justification, counting two Han, three half-em punctuation areas and one half-em space. Actual Sans JP Regular shaping gives 5,000 by default and 3,500 with `palt`. For ordinary `漢、字` the same feature takes 3,000 down to 2,500. Unconditional narrowing misses the context in both cases. Test line-final stops and commas separately under JLREQ §3.1.9.

| Japanese run, Regular | Default | `kern` off | `pwid` | `palt` |
| --- | ---: | ---: | ---: | ---: |
| Sans `あいっカトィ` | 6,000 | 6,000 | 6,000 | 5,180 |
| Serif `あいっカトィ` | 5,960 | 6,000 | 5,960 | 4,861 |
| Inherited Sans Mono `あいっカトィ` | 6,000 | 6,000 | 6,000 | 6,000 |

Isolated kana all measured 1,000. In Serif the pair トィ already loses 40 units in a run. Turning off kerning also takes `学生は学校へ行く。` from 8,980 to 9,000. Do not infer rigid setting from nominal widths. Test a kana-only option across all regions, including within Chinese and Korean paragraphs. Keep punctuation independent. Test JP and JP-N with the same defaults when JP-N is built.

Setting `chws` or `vchw` explicitly did not change the 5,000-unit sequence in these files. Check [contextual spacing](https://learn.microsoft.com/en-us/typography/opentype/spec/features_ae#chws) against application layout such as [CSS text-spacing-trim](https://www.w3.org/TR/css-text-4/#text-spacing-trim-property). Give only one layer responsibility for each adjustment. Test ruby, line starts and ends, hanging punctuation, breaks, justification and vertical layout in real applications before changing defaults.

## Reproduce

Use Python 3.10+, fontTools and uharfbuzz (measured with 0.57.0, HarfBuzz 15.0.0). Put both punctuation packages for Sans and Serif, Regular and Bold, in `archives/` and run from the repository root. [The probe](../../../tools/spacing_probe.py) verifies eight archive SHA-256 digests and the Part 1 identities. [The specimen](../../../tools/spacing_proof.py) uses the released contours. The offline tests read the checked-in tables.

```sh
python tools/spacing_probe.py archives work/reports
python tools/spacing_proof.py archives work/reports/future/regional-spacing.svg
python tools/test_future_targets.py
```

The run table reports horizontal totals unless labelled vertical. Each run has one explicit shaping script and language. Korean samples use `Hang` or `Hani` with `ko`, the unspaced Chinese examples use `zh-TW`, and Japanese text uses `ja`. The single and sequence columns use the selected face's regional language. Feature switches are independent. The punctuation table records the first context glyph and four separate mark measurements in the order shown. The context is `漢…字` or `가…나`. Ink coordinates are rounded bounding-box midpoints measured from the upper left, with a horizontal baseline at 880 and the vertical axis at 500. They describe geometric placement only.

The probe shapes runs directly, without system fallback, automatic script segmentation or a paragraph layout engine. Counts cover 66 selections, 120 face/language/script combinations, two directions, three selector states and four marks. The measurements establish what these releases do in those cases. They leave historical accuracy, optical quality, other weights, real line composition and application interoperability for further review.
