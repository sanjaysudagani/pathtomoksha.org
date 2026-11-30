# Path to Moksha

An open Hindu scripture library featuring the Mahābhārata, Bhagavad Gītā, and the complete English Vālmīki Rāmāyaṇa. The Rāmāyaṇa translation spans seven kāṇḍas, 606 sargas and 18,761 passage units. It is a first-pass translation by Sanjay Sudagani without independent specialist review. The Sanskrit transcription and Roman transliteration are not redistributed while their reuse terms are verified. Mahāpurāṇas and Garuḍa Purāṇa remain in source preparation at `/works-in-progress/`. Upapurāṇas, Vedas and Upaniṣads remain planned. The original Sanskrit reader is provided as static HTML, with stable source links and optional automatic Roman transliteration. Essential reading works without JavaScript, accounts, or a database.

## Build and verify

Run from the repository root using Python 3.10 or later.

```sh
python3 scripts/build.py
python3 -m unittest discover -s tests -v
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open http://127.0.0.1:8000/. The build checks the decompressed XML against a pinned SHA-256 and stages a fresh distribution. Tests compare each rendered Sanskrit line group, including nested groups, against the frozen XML in source order. They check internal page links, asset presence, and selected transliterations. The per-parva counts are in docs/sarit-inventory.json. Independent textual collation and translation review remain pending.

For browser verification, run `node tests/frontend_browser.mjs` after building (Node 22+ and Chrome/Chromium). See [frontend verification](tests/FRONTEND.md). The public build includes the complete English Rāmāyaṇa translation; the supplied Sanskrit and transliteration files remain private.

## GitHub and Cloudflare

Push the source tree and compressed source snapshot to your public GitHub repository. Generated assets and local study examples are ignored by Git. The Verify reader workflow builds and checks pushes and pull requests. On pushes to `main`, a second job deploys the verified static build with Wrangler. Add GitHub repository secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`; scope the token to the target Cloudflare account and Workers Scripts edit permission.

In Cloudflare Workers & Pages, connect the GitHub repository to the Worker named path-to-moksha. Choose main as the production branch, the repository root as the working directory, and these commands:

| Setting | Value |
| --- | --- |
| GitHub workflow | `Verify reader` builds and checks every change; its `Deploy to Cloudflare Workers` job runs on successful pushes to `main` |
| Deploy command | `npx --yes wrangler@4.34.0 deploy` |
| Static assets | `./dist`, configured in `wrangler.toml` |

Run a first deployment on the workers.dev address. Check the homepage, a chapter from the first and last parvas, a missing URL, and the response headers. Then attach pathtomoksha.org as the Worker custom domain. For rollback, redeploy the previous known-good version in the Worker deployment history and revert the release commit on main before the next deployment.

[Cloudflare build configuration](https://developers.cloudflare.com/workers/ci-cd/builds/configuration/)

## Contributing and licensing

Include the affected edition and XML locator with any source or transliteration issue. Keep editorial corrections separate from the frozen XML. Run the full tests before opening a pull request.

Project software uses MIT. The SARIT Mahābhārata corpus and derived transliteration use CC BY-SA 3.0. The Rāmāyaṇa English translation is credited to Sanjay Sudagani and is published as a first-pass draft. Its Sanskrit electronic text is omitted pending source reuse verification. See LICENSE and NOTICE.md.
