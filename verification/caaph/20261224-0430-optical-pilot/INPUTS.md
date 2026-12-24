# Rebuild inputs

Fetch these already published original inputs by tag or exact commit, verify their Git blob hashes before rebuilding. Use the listed filename in the working directory. For 102/104 inputs use original work/coverage/{pixel-components.txt,pixel-hk.tsv}, work/formats/grids/HK-{8,12}.txt; for CAAPH masks use exact commit 30160082f93619fb08b9b263579e7b2839efbf86 path verification/caaph/20261223-0830-caaph-pixel-pair/patterns-{12,13}.json.

- 102-components.txt: d11f9285f9c8329dfdf660aa1c7fa1a265f1dbaa
- 102-recipes.tsv: f705d57d093beb7fa52d8ae3d0af6bf41a129edd
- 102-grid8.txt: da8b6772e2ad04bb777102c3a71ec9b3a523ebcd
- 102-grid12.txt: 1ac1701472bb9dc543f7e382f1a38874746727c6
- 104-components.txt: da9584218f5a7d45b970da13ed79b1b6c8ed384a
- 104-recipes.tsv: f705d57d093beb7fa52d8ae3d0af6bf41a129edd
- 104-grid8.txt: da8b6772e2ad04bb777102c3a71ec9b3a523ebcd
- 104-grid12.txt: 1ac1701472bb9dc543f7e382f1a38874746727c6
- patterns-12.json: d19807c20779fe3c7b2f87f0b681b343f70e7f06
- patterns-13.json: a8c5747cecdb12870df7544d5ed18332a00099bd

Reference: https://www.unicode.org/ivd/data/2025-07-14/IVD_Charts_CAAPH.pdf (SHA-256 bb95c874e3b334c92e46d8cdfeb82002490a93bb8d2b4c511a77c0514dd9bf40). Render PDF page 2: pdftoppm -f 2 -l 2 -r 240 -png -singlefile reference.pdf page2-high; crop equal 116×100 pixel glyph-only panels using Pillow: M (1217,1542,1333,1642); J (1367,1542,1483,1642). Save ref-M.png/ref-J.png; inspect actual glyphs. Run python build_pilot.py; node verify.cjs (set exact Chrome159 executable path if needed; source preflight used 159.0.8154.112), then python verify_pixels.py. Do not use the generated answer key in participant-facing outputs. No participant data included.
