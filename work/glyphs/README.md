# Editable glyph sources

Create a drawing here even if it has no encoding or planned release. Keep three decisions separate.

| Decision | Where to edit |
| --- | --- |
| What does this form look like in this master? | This directory |
| Which forms might reproduce a particular source record? | [Versioned mappings](../mappings/README.md) |
| Which sets belong in an edition? | [Release profiles](../reports/future/release-profiles.tsv) |

A **form ID** such as `g00000134` is permanent. Its name carries no character code, registry position, region, style, font glyph index or release number. The drawing key is the pair of master and form ID. Never renumber forms after inserting a row or moving a file. A build may assign its own glyph indices.

## Authoring

The [additional masters](extended/README.md) reserve g00012468 through g00155855. The [parametric sources](parametric/README.md) reserve g00012239 through g00012467 across masters. They have their own drawing and identity checks. Include these IDs when allocating new drawings.

1. Choose an unused ID (`g` and eight decimal digits) across all masters. Keep the same ID across masters for the same intended form. For an independent variant allocate another ID. Retain earlier forms needed for old documents.
2. Add an unencoded format 2 GLIF named after the ID under a [master](masters.tsv). Nested directories are allowed. See [a straight mark](Sans-Regular/g00000001.glif) and [a wave](Serif-Regular/g00000005.glif). Use font units, horizontal and vertical advances, and `public.verticalOrigin` where needed. An omitted GLIF advance is zero. Components reference form IDs in the same master. Record drawing provenance and review evidence alongside the art.
3. Run the source check below. Unmapped drawings are valid. An embedded Unicode value, duplicate key, missing component or component cycle fails the check. Commit the source before or independently of any mapping.
4. For a shared correction, edit that master’s drawing once. To preserve the old design, make a new form and change only the affected mapping links. Recheck components, metrics and rendering for all affected uses. Do not infer equivalence from a shared Unicode destination or a similar outline.

The [Sans](Sans-Regular/donors.tsv) and [Serif](Serif-Regular/donors.tsv) donor lists reference unmodified CFF outlines and metrics already in this repository. A donor name is local to its pinned original collection. It is never an output glyph ID. The source reader checks the Git blob and units per em. The first five faces share CFF, horizontal and vertical metrics, and vertical origins. Face zero reads those shared tables by name. Regional character selection happens separately.

To edit a donor, first export a GLIF to a scratch path. Keep the ID for a shared change, remove that master’s donor row and add the GLIF. For a fork, leave the donor entry intact and change both the GLIF name and filename to the new ID. Exporting a contour does not preserve CFF instructions or hints. Retain the original source for comparison.

```sh
python tools/glyph_sources.py Sans-Regular
python tools/glyph_sources.py Serif-Regular
python tools/glyph_sources.py Sans-Regular --export g00000134 > /tmp/g00000134.glif
python tools/test_glyph_sources.py
```

## Initial sources and scope

Each Regular master contains **12,238 form IDs**. Of these, 12,222 reference existing Noto outlines and 16 are directly editable marks. The same donor can serve several IDs in one style when the other style distinguishes the forms. Count unique drawings and verified character coverage separately.

- The 16 GLIFs per master preserve the default eight horizontal and eight vertical drawings from the [project's Marks v1 experiment](https://github.com/c933103/cjkfont1/blob/806b9245e2828e16c6d4d8382d32e4e69dc42616/work/marks/marks.py). The extraction used its cubic contours, 70-unit end trims, zero advances and vertical origins of 880 or −120. Contextual `ss01` substitutions, the encoder and application behavior remain in that prototype.
- Pinned donors retain their [Sans](../../Sans/LICENSE) and [Serif](../../Serif/LICENSE) source licenses. The [reference audit](../../tools/audit_glyph_references.py) reconstructs candidate links. Adding or replacing a candidate requires reviewing the evidence, without regenerating IDs.
- This is the outline source workflow for new compatibility work. Existing [component recipes](../coverage/README.md), [variable masters](../noto-regions/README.md) and [native pixel grids](../formats/grids/README.md) retain their source formats. Preserve independent native drawings for each pixel size. No production release was rebuilt.
