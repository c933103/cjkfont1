# MJ alternate-donor screening: top eight manual preliminary review
Pin: IPAmj 006.01 and the exact CJKFont1 Noto Regular source font files recorded in alternates.json. This sheet compares the actual IPAmj registered glyph with current and highest-scoring Adobe-Japan1 alternate for each style. It is a review aid, not a chart or a new mapping.

Eight rows had both style scores improve by at least 0.02, on the same alternate. Four clearly demonstrate ranking failure, not a correction:
- U+5192 E0102: reference upper box has horizontals meeting the right edge; alternate E0101 has detached inner horizontal strokes. Keep E0100 provisionally.
- U+53F1 E0102: reference diagonal of 七 crosses the vertical and extends left. E0101 starts at the vertical, unlike reference and E0100. Keep current provisionally.
- U+5BDB E0102: reference has no dot inside the lower 見 hook; E0101 adds one. Keep current provisionally.
- U+6709 E0102: reference inner horizontals in the lower component join the right vertical; E0101's ends detach. Keep current provisionally.

U+818A E0102, U+892B E0102, U+8CC7 E0103 and U+908A E0108 require closer component and official registration-chart review before any decision. The sheet alone does not establish identity of these remaining alternatives. Seven rows corroborate the current mapping in GenZui; U+908A is absent there. None of the eight are adopted or certified by this screen. No font or source mapping change. The existing U+6B21 correction is separate.

Reproduce by running review-top.py from the exact preserved screen and font inputs. Output top8-comparison.png, with FreeType unhinted raster glyphs selected by recorded GID and IPAmj cmap14. Keep baseline/current/alternate distinct. Compare to the individual official chart before any adoption.
