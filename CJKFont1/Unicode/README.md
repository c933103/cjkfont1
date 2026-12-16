# CJKFont1 Unicode downloads

Choose a family and weight, then install **both** collections. The Unicode TTC provides Parts 1 and 2. The Han TTC provides Parts 3 and 4. Use the same version for all four parts. Sans Regular and Bold also include Sans Mono.

| Preview | Individual TTCs | Paired ZIPs | Checks |
| --- | --- | --- | --- |
| [0.111](0.111/INSTALL.txt) | [Sans](0.111/Sans/) · [Serif](0.111/Serif/) | [All 14 packages](https://github.com/c933103/cjkfont1/releases/tag/v0.111-unicode) | [TTC SHA-256](0.111/SHA256SUMS) · [ZIP SHA-256](https://github.com/c933103/cjkfont1/releases/download/v0.111-unicode/SHA256SUMS) · [Coverage](0.111/coverage.tsv) |

## Publishing a verified preview

1. Update the version, [source files](../../work/unicode/) and per-weight coverage report. Run [Build and verify Unicode base fonts](../../.github/workflows/unicode-base.yml) on `main` and wait for all 14 builds to pass.
2. While the build artifacts are available, update [unicode-publication.json](../../.github/unicode-publication.json) on `main`. Set `version` to the new version string, `run` to the numeric Actions run ID and `source` to the full commit SHA that produced it.
3. Check [Preserve verified Unicode fonts](../../.github/workflows/publish-unicode.yml). It verifies the ZIPs against the run and both TTCs against [coverage.tsv](../../work/unicode/coverage.tsv), commits the version directory, then publishes and checks the original ZIPs under `v<version>-unicode`. Add the new links here and to the [project README](../../README.md).

Ordinary test builds remain temporary. The publication workflow can also run manually on `main` with the same manifest. It refuses to replace existing files with different contents. Use a new version for revised fonts.
