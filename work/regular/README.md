# Regular development fonts · 0.101

These editions use face 4 (Hong Kong) of the Regular Noto CJK Sans and Serif collections in this repository as their starting point. The Kai regional studies also consult the corresponding JP, KR, SC and TC Serif faces. The source revision is `f8d157532fbfaeda587e826d4cd5b21a49186f7c`. The source fonts and drawings carry the SIL Open Font License in `Sans/LICENSE` and `Serif/LICENSE`.

[Download the versioned GitHub Release](https://github.com/c933103/cjkfont1/releases/tag/v0.101) · [Choose the 24-bit or compatibility edition](release/README.md) · [View the four vector proof sheets](proofs/CJKFont1-Regular-Proofs.pdf) · [Download individual Kai study fonts](studies/)

## Hong Kong Serif

- [x] Map all **5,033** distinct code points in the Digital Policy Office's published HKSCS JSON snapshot and all **17,669** Unicode 18 ideographs with a Hong Kong source reference. These inventories overlap. The original Serif HK missed 11 and 2 respectively. The two missing ideographs occurred in both inventories.
- [x] Draw 𫬷 (U+2BB37) and 𭉝 (U+2D25D) from the mouth in 嗰 and the full right-hand donors 騎 and 殊. The positions and heights of the mouths follow the H-column witnesses individually. 㗩 (U+35E9) and 𢫏 (U+22ACF) already have the relevant 羽 and 冚 shapes in this Serif source.
- [x] Add ŋ ɐ ɔ ɛ ɪ ɵ ʃ ʊ ˆ with proportional advances, and ⿼ ⿽ ⿾ ⿿ ㇯ ㇤ ㇥ on the ideographic em. The phonetic drawings and provenance are in `phonetics.py`. `regional.json` records which shapes use original contours, transformations and new paths. U+31EF is the ideographic subtraction operator.
- [x] Preserve all 44,777 original nominal mappings and the 30 variation sequences of this **individual HK face**. The combined total is **44,795** nominal mappings. The script explicitly includes the variation selectors when reducing a full 65,535-glyph CID font to make room. The earlier development build lost the format 14 table at this step.
- [ ] Extend coverage beyond the two HK inventories to the remaining project-wide repertoire.

References: [HKSCS code-point inventory](https://www.digitalpolicy.gov.hk/open_data/ccli/HKSCS2016.json), [Hong Kong's amendments](https://www.ccli.gov.hk/en/hkscs/what_is_hkscs.html), [H-column drawings for 𭉝 and 𫬷, p. 2](https://www.unicode.org/L2/L2021/21159-irgn2507-hksar-ext.pdf), [H-column drawing for 㗩, p. 2](https://www.unicode.org/irg/docs/n2849r-HKSARHorizontalExtension.pdf), [Unicode 18 Unihan](https://www.unicode.org/Public/18.0.0/ucd/Unihan.zip), [description characters](https://www.unicode.org/charts/PDF/U2FF0.pdf), [CJK strokes](https://www.unicode.org/charts/PDF/U31C0.pdf).

## Kangxi Sans and Serif

- [x] Select 15 mappings independently in each family against the **Watanabe corrected edition** (渡部温訂正版). The seven changes to the starting HK defaults are 青 靖 靘 靚 靜 靕 靗. The eight confirmed existing defaults are 靑 ⾭ 骨 ⾻ 黃 ⿈ 黑 ⿊. The selections distinguish the divided lower form in the 青 family, the upper compartment of 骨, and the internal strokes of 黃 and 黑. Radical mappings share their ideographic forms where attested.
- [x] Keep each family's inherited coverage (Sans 44,810, Serif 44,777). Persistent KX selections were exercised in the named faces with zh-HK, zh-Hans, zh-Hant, ja, ko and und language settings, horizontally and vertically. Layout tests compare all 30 source sequences in each face.
- [ ] Review the remaining KX defaults against the dictionary. Characters outside the recorded selections inherit the starting font.

Each row in `regional.json` gives the **Sans CID, Serif CID and scan page**, in that order. The digital viewer's scan page numbers are used throughout. Witnesses: [3132](https://www.kangxizidian.com/v3/index2.php?page=3132), [3133](https://www.kangxizidian.com/v3/index2.php?page=3133), [3134](https://www.kangxizidian.com/v3/index2.php?page=3134), [3280](https://www.kangxizidian.com/v3/index2.php?page=3280), [3433](https://www.kangxizidian.com/v3/index2.php?page=3433), [3439](https://www.kangxizidian.com/v3/index2.php?page=3439).

## Regular Kai

| Named study | Mapped characters | Source selection for 骨 · 青 · 靑 |
| --- | ---: | --- |
| JP | 45 | 45051 · 43532 · 43531 |
| KR | 45 | 45051 · 43532 · 43531 |
| SC | 53 | 45052 · 43532 · 43531 |
| TC | 57 | 45053 · 43533 · 43531 |
| HK | 61 | 45051 · 43532 · 43531 |
| KX | 3 | 45051 · 43531 · 43531 |

- [x] Draw an initial HK set with editable strokes and components. Horizontal anchors in `kai-strokes.txt` can be taken from measured edges of the actual HK Serif drawing. Each brush contour has its own pressure profile. The drawing work includes the relative lengths in 土/士 and 未/末, the hook of 小, the joining strokes of 火/炎/焱 and the clearance inside 因/困.
- [x] Draw and test three regional controls, 骨 青 靑, on their ordinary Unicode code points. The upper compartment of 骨 switches sides for SC. TC uses sloping inner strokes and a sweeping left leg. The TC form of 青 also has a sweeping lower-left stroke. KX 青 uses the divided lower form attested in the dictionary. `kai-regional.txt` records the positional components for all six distinct source CIDs.
- [x] Carry additional completed HK drawings into JP, KR, SC or TC only when the complete source glyph has the very same CID there. The KX study includes the three historically checked controls. Study faces contain only the drawings counted in the table.
- [ ] Draw the outstanding regional forms and extend these studies to the project repertoire. Review stroke character, weight and spacing against formal Kai exemplars at text sizes.
- [ ] Complete the cross-platform application checks in issue #1. The local application check used LibreOffice Writer on Linux. Exported PDF resources and extracted text identified the expected nine named fonts and preserved the sample characters.

## Reproduce

From the repository root with Python 3.12:

```sh
python -m pip install -r work/regular/requirements.txt
for target in hk kx-sans kx-serif kai; do
    python work/regular/build.py "$target" build/regular
done
python work/regular/verify.py build/regular
python work/regular/proof.py build/regular build/regular/CJKFont1-Regular-Proofs.pdf
```

The file `hk-inventory.txt` preserves the code-point sets used for this revision. To compare them with the two original published data files, pass `--hkscs HKSCS2016.json --unihan Unihan.zip` to `verify.py`. The script verifies their recorded SHA-256 digests.

On Linux with LibreOffice, Fontconfig and PyMuPDF, run `python work/regular/writer_check.py build/regular` to repeat the installed-font and copy-back check. The recorded run used LibreOfficeDev 26.8.0.0.alpha0 (2c87e51).

The HarfBuzz check compares glyphs, advances and offsets for every original HK scalar horizontally and vertically, all original variation sequences under all six tested language settings, mixed-script samples, and the selected KX CIDs. The Kai checks compare compiled outline commands by source CID across the six faces. The PDF uses paths from the built fonts so the specimen works without local CJK fonts.
