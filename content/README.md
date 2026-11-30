# Content library

This directory separates original inputs, normalized reading data, and the packages used by the public site build.

```text
content/
├── incoming/source-drop/       Original Pending Works folder, preserved as supplied
├── packages/                   Small, checksum-checked inputs consumed by scripts/build.py
├── sources/puranas/            Indexed 18-collection Sanskrit corpus and source manifest
└── translations/
    ├── epics/                  Validated Rāmāyaṇa and Garuḍa reading package
    └── mahabharata/             Source batches, checkpoints, and locator-validation report
```

## Build inputs

- `packages/puranas-source-input.zip` contains the Purāṇa source corpus, record index, manifest, and translation assignments. The GitHub build reassembles its eight checksummed `puranas-source-input.part-*` files before validation.
- `packages/epics-reading-input.zip` contains the validated Rāmāyaṇa and Garuḍa passage package.
- `packages/mahabharata-import-manifest.json.gz` contains passages mapped to the pinned SARIT source. The companion `mahabharata-source-batches.zip` preserves the supplied batches and checkpoints for direct access; GitHub stores that archive as two checksummed segments and the builder restores the public download.

`incoming/source-drop/` retains the complete original 1.8 GB folder without flattening or deleting files. It is excluded from Git because it contains redundant full dumps and scan archives. The compact packages above are the reproducible inputs for the published pages; the Purāṇa package is segmented only in the repository to keep each Git object within practical upload limits.

See [publication status](PUBLICATION_STATUS.md) for exact coverage, warnings, and source credits.
