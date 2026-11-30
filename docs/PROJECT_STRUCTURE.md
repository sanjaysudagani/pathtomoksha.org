# Workspace map

```text
pathtomoksha.org/
├── assets/                 Public styles, reader code, and artwork
├── content/                Organized source texts, translation batches, and build packages
│   ├── incoming/           Original source drop; preserved and excluded from Git
│   ├── packages/           Compact, reproducible public-build inputs
│   ├── sources/            Indexed Sanskrit source data
│   └── translations/       Supplied translation manuscripts and import report
├── docs/                   Project notes, inventories, and workspace map
├── scripts/                Corpus importers, validators, page generators, and build
├── sources/                Pinned public Mahābhārata source edition
├── tests/                  Release, source-integrity, and browser checks
├── local-translation/      Private checkpoints, worker state, and review drafts
└── dist/                   Generated site output; rebuilt by scripts/build.py
```

`scripts/build.py` stages only the public pages and assets. `content/incoming/` and `local-translation/` are local inputs and working state; neither is copied wholesale into the public site.
