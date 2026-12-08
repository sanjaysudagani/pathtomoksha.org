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
   (`1a0c82cb26323e2fdee1d2eac7b749c4`). On 2026-12-08, the Cloudflare dashboard
   for that account showed the Workers **Free** plan as current ($0), a static-assets-only `path-to-moksha` Worker attached to `pathtomoksha.org`,
   and 0/100,000 requests and 0/200,000 observability events for the current
   UTC day. Cloudflare notes that metrics are unavailable for Workers with only
   static assets and those requests are served at no charge. The zone is active and on the Free Website
   plan. The current build measured 10,413 static files (9,587 below the Free
   per-version limit) and a largest file of 15,463,409 bytes (below 25 MiB).
   Static asset requests and storage are free; excess Worker invocations on
   Free fail at the daily cap instead of becoming paid overage. The first
   verified production deploy creates the
   `path-to-moksha` Worker and attaches `pathtomoksha.org` as a Custom Domain;
   Cloudflare manages its DNS record and certificate. `workers_dev = false`
   keeps the production Worker off a separate `workers.dev` URL.
4. Confirm the repository's `CLOUDFLARE_API_TOKEN` is an account-owned token
   scoped to account `1a0c82cb26323e2fdee1d2eac7b749c4`. Because the first
   deployment creates a Worker and custom domain, its initial permissions must
   allow Worker creation (`Workers Admin` at the Workers product scope) and
   `Workers Routes Write` scoped to the `pathtomoksha.org` zone. After the
   Worker and domain are created, replace it with a token limited to `Editor`
   on `path-to-moksha`; keep the zone route scope only if future deployments
   will change the custom-domain connection. Billing permissions are not needed
   for deployment. Do not print, copy into files, or request the token value.
5. Confirm all resources and the expected release fit verified free limits.
   The evidence above verifies the current Workers plan and static asset fit.
   The deployment token's scopes are not inspectable through GitHub; the
   workflow uses the configured account ID, and the production deploy result
   must verify its access. A permission failure must be fixed without broadening
   billing access or changing plans.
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
