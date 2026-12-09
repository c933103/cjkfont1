/* Run with FreeType 2.15+ against one CFF face and its OFF 5 counterpart. */
#include <ft2build.h>
#include FT_FREETYPE_H
#include <stdio.h>
#include <stdlib.h>

static int ink(FT_GlyphSlot glyph, int x, int y) {
    const FT_Bitmap *b = &glyph->bitmap;
    int col = x - glyph->bitmap_left, row = glyph->bitmap_top - y;
    if (col < 0 || row < 0 || col >= (int)b->width || row >= (int)b->rows)
        return 0;
    return b->buffer[row * b->pitch + col];
}

int main(int argc, char **argv) {
    FT_Library lib;
    FT_Face cff, modern;
    if (argc < 5 || FT_Init_FreeType(&lib) || FT_New_Face(lib, argv[1], 0, &cff)
        || FT_New_Face(lib, argv[2], 0, &modern))
        return 1;
    if (modern->num_glyphs != strtol(argv[3], NULL, 10)) return 2;
    FT_UInt gid, oldgid;
    unsigned count = 0;
    for (FT_ULong cp = FT_Get_First_Char(cff, &oldgid); oldgid; cp = FT_Get_Next_Char(cff, cp, &oldgid)) {
        gid = FT_Get_Char_Index(modern, cp);
        if (!gid || FT_Load_Glyph(modern, gid, FT_LOAD_NO_SCALE | FT_LOAD_NO_HINTING)) return 3;
        count++;
    }
    for (int j = 4; j < argc; ++j) {
        FT_ULong cp = strtoul(argv[j], NULL, 16);
        gid = FT_Get_Char_Index(modern, cp);
        if (!gid) return 4;
        for (int size = 24; size <= 96; size *= 2) {
            if (FT_Set_Pixel_Sizes(cff, 0, size) || FT_Set_Pixel_Sizes(modern, 0, size)) return 8;
            FT_Int32 flags = FT_LOAD_RENDER | FT_LOAD_NO_HINTING | FT_LOAD_NO_BITMAP;
            if (FT_Load_Char(cff, cp, flags) || FT_Load_Glyph(modern, gid, flags)) return 5;
            FT_GlyphSlot a = cff->glyph, b = modern->glyph;
            if (a->advance.x != b->advance.x || a->bitmap.pixel_mode != FT_PIXEL_MODE_GRAY
                || b->bitmap.pixel_mode != FT_PIXEL_MODE_GRAY) return 6;
            unsigned total = 0, delta = 0;
            for (int y = -size; y <= 2 * size; ++y)
                for (int x = -size; x <= 2 * size; ++x) {
                    int av = ink(a, x, y), bv = ink(b, x, y);
                    total += av + bv; delta += abs(av - bv);
                }
            if (!total || delta > total * 0.10) {
                fprintf(stderr, "U+%04lX GID %u at %d px: ink difference %u/%u\n", cp, gid, size, delta, total);
                return 7;
            }
        }
    }
    printf("%s: %u cmap entries load; %d sampled outlines rasterize at 24/48/96 px\n", argv[2], count, argc - 4);
    FT_Done_Face(cff); FT_Done_Face(modern); FT_Done_FreeType(lib);
    return 0;
}
