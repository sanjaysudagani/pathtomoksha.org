# Free-tier architecture

Path to Moksha is generated as a static site. `scripts/build.py` renders pages
and assets into `dist/`; Wrangler publishes those assets through the existing
`path-to-moksha` Worker configuration. GitHub Actions is the sole production
orchestrator. Scripture rendering, search data, and navigation do not require a
runtime database or third-party API.

## Capacity checks

Measure each candidate build before release:

```sh
python3 scripts/build.py
python3 - <<'PY'
from pathlib import Path
root = Path('dist')
files = [p for p in root.rglob('*') if p.is_file()]
sizes = sorted((p.stat().st_size, p.relative_to(root).as_posix()) for p in files)
print(f'files={len(files)} bytes={sum(size for size, _ in sizes)}')
print(f'largest={sizes[-1][0]} bytes path={sizes[-1][1]}')
print(f'over_10MiB={sum(size > 10*1024*1024 for size, _ in sizes)}')
print(f'over_25MiB={sum(size > 25*1024*1024 for size, _ in sizes)}')
PY
```

Compare measured files and sizes with the current limits for the exact
production account and Workers plan. Free static-asset request pricing does not
establish that account's plan, and it does not verify Worker invocation
eligibility. Keep enough headroom for the next corpus increment; stop before
deploying if a limit or billing implication is unknown. Do not split resources
across accounts to evade a limit.

At the 2026-12-08 release candidate build, after gating the unverified
Upaniṣad texts, the output measured 10,392 files and 445,519,457 bytes; the
largest file was
`downloads/mahabharata-source-batches.zip` at 15,463,409 bytes, with no file
over 25 MiB. Against Cloudflare's documented 20,000 static files per Worker
version and 25 MiB maximum per file, that is 9,608 file slots of headroom. These
measurements were repeated on 2026-12-08 and match. In the configured account
`1a0c82cb26323e2fdee1d2eac7b749c4`, the Cloudflare Workers Plans dashboard showed
**Free — Current plan ($0)**. The Workers & Pages account overview showed no
projects and usage of 0/100,000 requests and 0/200,000 observability events for
the current UTC day. This confirms the current plan and current observed usage;
it does not predict future traffic. Cloudflare documents that static-asset
requests are free and unlimited, asset storage has no additional cost, and
requests to Worker code are subject to plan limits. On Free, excess Worker
requests fail with Error 1027 instead of becoming paid overage. The configured
site uses static assets first and does not enable `run_worker_first`. The Worker
code can therefore be invoked only for requests that do not match a static
asset; if the Free daily invocation cap is reached, such requests can fail.

See the [current Worker limits](https://developers.cloudflare.com/workers/platform/limits/)
and [static asset billing and limitations](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/).
The account's Billable Usage API is unavailable to this connection; this
release does not rely on it to establish current Workers eligibility because
the dashboard explicitly identifies Workers Free and shows no deployed Worker
projects. Recheck the plan and usage after release. No plan upgrade, billing
setting, or paid resource was changed.

Keep generated content static, avoid runtime work for static requests, and do
not add paid APIs, databases, analytics, monitoring, or storage. Revisit
packaging and chunking only when measured asset counts, sizes, or browser
performance show a concrete need; preserve canonical URLs and reader
accessibility.

## Release evidence

Record the candidate's file count, total bytes, largest asset, files exceeding
10 MiB and 25 MiB, local build duration, and CI/deploy durations. Cloudflare
account limits, actual free headroom, and current billing exposure must be
verified in the configured account at release time; repository configuration
alone is not evidence of those values.
