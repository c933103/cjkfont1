# CJKFont1 Pixel

CJKFont1 Pixel is a distinct typeface with three designs drawn on native 8 × 8, 10 × 10 and 12 × 12 grids. The designer chooses stroke positions, gaps and proportions separately at each size. The editable grid is the source of truth for every glyph. The cloned Noto outlines serve as references for character structure and regional forms.

## How the sizes differ

In the HK study, the two horizontals above 口 distinguish 吉 from 𠮷. At 8 px the designer keeps one empty row inside 口. The 10 px drawing uses two rows, and the 12 px drawing also widens the opening.

| Grid | 吉 upper / lower horizontal | 𠮷 upper / lower horizontal | Opening inside 口, width × height |
| --- | --- | --- | --- |
| [8 px](HK-8.txt) | 7 / 5 cells | 5 / 7 cells | 3 × 1 cells |
| [10 px](HK-10.txt) | 9 / 7 cells | 7 / 9 cells | 3 × 2 cells |
| [12 px](HK-12.txt) | 10 / 8 cells | 8 / 10 cells | 5 × 3 cells |

## Art and release formats

Release exactly one weight at each size, Regular (400). All exports use that weight. There is no variable weight axis.

Each grid feeds both the native bitmap files (BDF and embedded EBDT/EBLC strikes) and the installable outline editions. The outlines trace the occupied cells of that same drawing. The [exporter](../bitmap.py) selects each native strike in FreeType and compares its pixels, baseline and advance against the grid.

The current HK study covers 十, 吉 and 𠮷. The full design calls for a drawing at every target size, including for rare characters. Assess regional distinctions separately on each grid before scheduling regional editions. Use pixel-preserving enlargement to inspect small differences. [Project tracker](https://github.com/c933103/cjkfont1/issues/1)
