# Path to Moksha

An open Hindu scripture library with the complete first-pass English translation of all eighteen parvas of the SARIT Kumbhakonam Mahābhārata and the Vālmīki Rāmāyaṇa. Each Rāmāyaṇa sarga lets readers choose Sanskrit, Roman transliteration, word meanings and English independently. Its supplied Sanskrit transcription follows the electronic Baroda Critical Edition text identified as the Tokunaga/Smith text; it has not been independently corrected. Both English translations are first-pass drafts without independent specialist review. The Purāṇa catalog lists the traditional eighteen Mahāpurāṇas, including Garuḍa Purāṇa, and lists Vāyu Purāṇa separately; Vāyu appears as an additional collection in the supplied Sanskrit source archive. The Bhagavad Gītā index links to the eighteen chapters within Bhīṣma Parva; it does not republish them as a separate edition. Source preparation and review status are summarized at `/works-in-progress/`. Upapurāṇas, Vedas and Upaniṣads remain planned. Chapters are static HTML with source identifiers and source-checked Roman transliteration. Reading requires no account, JavaScript, or database.

## Build and verify

Run from the repository root using Python 3.10 or later.

```sh
python3 scripts/build.py
python3 -m unittest discover -s tests -v
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open http://127.0.0.1:8000/. The build checks the decompressed XML against a pinned SHA-256 and stages a fresh distribution. Tests compare each rendered Sanskrit line group, including nested groups, against the frozen XML in source order. They check internal page links, asset presence, and selected transliterations. The per-parva counts are in docs/sarit-inventory.json. Independent textual collation and translation review remain pending.

## Translate on an Apple Silicon Mac

The optional local worker drafts English and contextual word meanings from the pinned Sanskrit. Its saved checkpoint contains 106 pre-existing drafts. The source queue covers 18 parvas, including chapter headings, prose and edition notes.

Run these commands from the project folder. Setup requires Apple command-line development tools and downloads about 10 GB of model weights once.

```sh
./scripts/setup_local_engine.sh
python3 scripts/local_translate.py start
```

The optional local worker reads two local models from disk, one at a time. Dharmamitra MITRA translates passages and distinct Sanskrit forms. Gemma uses those readings to suggest contextual meanings for printed spans. Its output is marked as unreviewed drafts.

| To | Use |
| --- | --- |
| Check progress | `python3 scripts/local_translate.py status` |
| Read a chapter as it fills in | Open `local-translation/reading/` |
| Pause after the current piece | `python3 scripts/local_translate.py pause` |
| Continue after a pause or restart | `python3 scripts/local_translate.py start` |
| Import Codex edits against source IDs and hashes | `python3 scripts/local_translate.py sync-codex` |
| Retry pieces with a recorded error | `python3 scripts/local_translate.py start --retry-failed` |

The worker saves each English passage and completed set of word meanings in `local-translation/drafts.sqlite3`. The JSON file `local-translation/codex-review-drafts.json` is a compact source linked export of saved English and available glosses for Codex review. It is not a full copy of the SQLite checkpoint.

The models were deleted and local generation stopped at a saved checkpoint. The full checkpoint stays in `local-translation/drafts.sqlite3`. The compact JSON exports saved passages. To revise English, set `codex_reviewed` to `true`, write the new text in `codex_english`, and keep `reviewed` set to `false`. Run `python3 scripts/local_translate.py sync-codex` after editing. Sync checks the source edition, IDs and hashes. It does not approve or publish drafts. The project ignores the `local-translation/` directory in Git.

The source-linked draft export can travel with a Codex workspace. This native app workspace does not have the project files or review JSON attached. A Mac-local file is not automatically provided to Codex. Run `python3 scripts/local_translate.py prepare-codex-review --to /path/to/shared/workspace/codex-review-drafts.json` to copy the JSON into a shared workspace, then attach it there so its contents are available in the session. The export records machine-drafted English beside source IDs and hashes. Keep it marked as a draft.

## Review supplied translation batches locally

Supplied whole-unit drafts are validated against the pinned Sanskrit, then stored
in separate review tables in the existing SQLite checkpoint. They do not overwrite
previous word or model records and are not published by the public build.

```sh
python3 scripts/import_translation_batches.py --output local-translation/import-review/validated.json local-translation/import-review/input-{1..6}.md
python3 scripts/translation_review.py local-translation/import-review/validated.json --dry-run
python3 scripts/translation_review.py local-translation/import-review/validated.json
python3 scripts/build_translation_review.py
python3 scripts/serve_translation_review.py
```

Open http://127.0.0.1:8001/ on this Mac. The preview is bound to loopback and
marked private, no-index and no-store. Its source is in
`local-translation/review-dist/`, outside the public `dist/`. Do not deploy this
directory or commit private draft data. Keep a local SQLite backup before an
import. The importer refuses mixed editions, missing or duplicated required
units, and conflicting records; exact re-imports do nothing. Source
validation is not linguistic approval. The private reader also shows editorial
source checks from the local ledger when present, with the supplied version
available for comparison. Rebuild the preview after recording new checks.
An AI source check is not independent specialist approval.

To run the repeatable Chrome checks (Node 22+ and Chrome/Chromium required):

```sh
node tests/frontend_browser.mjs
node tests/frontend_browser.mjs --review
```

The second command is only for Mac-local review output. For a WebKit smoke
check on a Mac with Xcode Command Line Tools, run
`python3 scripts/check_webkit_reader.py --review` (omit `--review` for a public-only
check). See [frontend verification](tests/FRONTEND.md) for the Chrome test scope.

## Content organization

The incoming source drop, normalized texts, translation batches, build packages, and publication coverage notes are organized under [`content/`](content/README.md). The original `Pending Works` drop is preserved at `content/incoming/source-drop/`; the compact, checksum-verified inputs used for the public build live in `content/packages/`. See [`content/PUBLICATION_STATUS.md`](content/PUBLICATION_STATUS.md) for corpus counts, translation coverage, attribution, and review limits.

## GitHub and Cloudflare

Push the source tree and compressed source snapshot to your public GitHub repository. Generated assets and local study examples are ignored by Git. The Verify reader workflow builds and tests pushes and pull requests with read-only access. In GitHub, require the verify check on main before merging.

In Cloudflare Workers & Pages, connect the GitHub repository to the Worker named path-to-moksha. Choose main as the production branch, the repository root as the working directory, and these commands:

| Setting | Value |
| --- | --- |
| Build command | `python3 scripts/build.py && python3 -m unittest discover -s tests -v` |
| Deploy command | `npx wrangler deploy` |
| Static assets | `./dist`, configured in wrangler.toml |

Run a first deployment on the workers.dev address. Check the homepage, a chapter from the first and last parvas, a missing URL, and the response headers. Then attach pathtomoksha.org as the Worker custom domain. For rollback, redeploy the previous known-good version in the Worker deployment history and revert the release commit on main before the next deployment.

[Cloudflare build configuration](https://developers.cloudflare.com/workers/ci-cd/builds/configuration/)

## Contributing and licensing

Include the affected edition and XML locator with any source or transliteration issue. Keep editorial corrections separate from the frozen XML. Run the full tests before opening a pull request.

Project software uses MIT. The SARIT corpus and derived transliteration use CC BY-SA 3.0. See LICENSE and NOTICE.md.
