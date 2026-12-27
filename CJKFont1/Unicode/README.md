# CJKFont1 Unicode downloads

## [Unicode 0.113 preview 2](https://github.com/c933103/cjkfont1/releases/tag/v0.113-ntm-preview2) with Name and Title Marks

Choose a family and weight, then install **both** collections. The Unicode TTC provides Parts 1 and 2. The Han TTC provides Parts 3 and 4. Use the same version for all four parts. Sans Regular and Bold also include Sans Mono.

Use the conventional ZIP for JP, KR, SC, TC, HK, MO or KX. The Name and Title Mark ZIP has HK, MO, TC and SC only. Choose matching parts, for example `CJKFont1 Unicode Sans MO Name and Title Mark Part 1` through `Part 4`. For Macau, replace both preview 1 collections with the matching preview 2 pair. The conventional MO face now accepts explicit mark selectors. The MO Name and Title Mark face also activates bare delimiters. See [how the marks work](../../work/marks-v2/README.md).

| Family | Conventional | Name and Title Mark |
| --- | --- | --- |
| Sans Regular | [ZIP](https://github.com/c933103/cjkfont1/releases/download/v0.113-ntm-preview2/CJKFont1-0.113-Sans-Regular-conventional.zip) | [ZIP](https://github.com/c933103/cjkfont1/releases/download/v0.113-ntm-preview2/CJKFont1-0.113-Sans-Regular-name-title-mark.zip) |
| Serif Regular | [ZIP](https://github.com/c933103/cjkfont1/releases/download/v0.113-ntm-preview2/CJKFont1-0.113-Serif-Regular-conventional.zip) | [ZIP](https://github.com/c933103/cjkfont1/releases/download/v0.113-ntm-preview2/CJKFont1-0.113-Serif-Regular-name-title-mark.zip) |

[All weights and inventories](https://github.com/c933103/cjkfont1/releases/tag/v0.113-ntm-preview2) · [ZIP checksums](https://github.com/c933103/cjkfont1/releases/download/v0.113-ntm-preview2/SHA256SUMS)

## Archived Unicode base preview

| Preview | Individual TTCs | Paired ZIPs | Checks |
| --- | --- | --- | --- |
| [0.111](0.111/INSTALL.txt) | [Sans](0.111/Sans/) · [Serif](0.111/Serif/) | [All 14 packages](https://github.com/c933103/cjkfont1/releases/tag/v0.111-unicode) | [TTC SHA-256](0.111/SHA256SUMS) · [ZIP SHA-256](https://github.com/c933103/cjkfont1/releases/download/v0.111-unicode/SHA256SUMS) · [Coverage](0.111/coverage.tsv) |

## Publishing a verified preview

The [paired build](../../.github/workflows/build-unicode-ntm-preview.yml) checks the source build and adds the eligible punctuation defaults. The [publication workflow](../../.github/workflows/unicode-ntm-preview.yml) verifies those exact packages before upload. Its public ZIPs have their own hashes. The procedure below is for preserving unmodified base collections.

1. Update the version, [source files](../../work/unicode/) and per-weight coverage report. Run [Build and verify Unicode base fonts](../../.github/workflows/unicode-base.yml) on `main` and wait for all 14 builds to pass.
2. While the build artifacts are available, update [unicode-publication.json](../../.github/unicode-publication.json) on `main`. Set `version` to the new version string, `run` to the numeric Actions run ID and `source` to the full commit SHA that produced it.
3. Check [Preserve verified Unicode fonts](../../.github/workflows/publish-unicode.yml). It verifies the ZIPs against the run and both TTCs against [coverage.tsv](../../work/unicode/coverage.tsv), commits the version directory, then publishes and checks the original ZIPs under `v<version>-unicode`. Add the new links here and to the [project README](../../README.md).

Ordinary test builds remain temporary. The publication workflow can also run manually on `main` with the same manifest. It refuses to replace existing files with different contents. Use a new version for revised fonts.
