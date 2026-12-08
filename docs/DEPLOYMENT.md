# Production deployment

Production releases follow one path: reviewed GitHub commit on `main` → the
`Verify reader` workflow → Wrangler deploy to the Worker configured in
`wrangler.toml`. Pull requests run build, unit, and browser checks; they do not
deploy. Never use a local Wrangler deploy as a shortcut around failed checks.

## Before a production merge

1. Confirm the release commit is based on current `main` and review its complete
   diff, including generated data and archives.
2. Pass the build, unit suite, browser suite, public-content provenance review,
   accessibility checks, and release isolation checks.
3. Confirm `wrangler.toml` targets the intended account
   (`1a0c82cb26323e2fdee1d2eac7b749c4`). On 2026-12-08, the Cloudflare
   dashboard showed Workers **Free — Current plan ($0)** and an existing
   static-assets-only `path-to-moksha` Worker attached to `pathtomoksha.org`.
   The account overview showed 0/100,000 requests and 0/200,000 observability
   events for that UTC day. Cloudflare says static-asset requests for this
   Worker are served at no charge; metrics are unavailable for static-assets-only
   Workers. The zone is active on the Free Website plan. The candidate build has
   10,413 files (9,587 slots below the 20,000 per-version limit) and a largest
   file of 15,463,409 bytes (below 25 MiB). No paid product or plan was enabled.
4. Keep `CLOUDFLARE_API_TOKEN` in GitHub Actions secrets. Secret values are not
   readable through GitHub and must never be printed or copied into project
   files. Wrangler must have the minimum Workers and custom-domain permissions
   for the existing Worker and zone. Billing permissions are not required for
   deployment.
5. Confirm the build fits the verified static-asset limits. The workflow uses
   the configured account ID and deploys only after verification. If
   authorization fails, resolve it with the minimum required scope without
   adding billing access or changing the plan.
6. Obtain any review required by repository policy. Do not bypass protection.

## Pipeline behavior

The workflow builds the static site and runs the Python unit and Chromium
browser suites before the deploy job can start. The deploy job runs only for a
push to `main`, uses the existing secret, and is serialized to prevent two
production deploy jobs from running at once. The GitHub repository is the
release source of truth.

After a production run, record the commit SHA, workflow run, Cloudflare
deployment/version, and live verification in the release record. Confirm HTTPS,
the homepage, representative deep links and reader controls, sitemap, robots,
static assets, response headers, and a real 404. A green build or a successful
deployment command alone does not prove the public site serves the intended
release.

## Credentials and cost

Store deployment credentials only as GitHub Actions secrets. Use the public
repository's standard hosted runner. Do not add a paid service, billing method,
plan upgrade, or usage-based resource for a release. See
[`FREE_TIER_ARCHITECTURE.md`](FREE_TIER_ARCHITECTURE.md) and
[`COST_CONTROL_POLICY.md`](COST_CONTROL_POLICY.md).
