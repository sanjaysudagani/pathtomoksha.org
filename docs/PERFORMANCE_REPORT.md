# Performance report

## Release candidate measurements (2026-12-08)

The static build contains 10,413 files totaling 369,790,264 bytes. Its largest
file is `downloads/mahabharata-source-batches.zip` at 15,463,409 bytes. No file
exceeds Cloudflare's documented 25 MiB per-file limit. The account permits
20,000 static files per Worker version; the candidate leaves 9,587 file slots.

The image optimizer converts 23 source images totaling 74,434,564 bytes into
46 responsive WebP variants totaling 2,908,164 bytes. See
`reports/image-optimization.json` for per-image sizes and hashes. The homepage
uses responsive image sources, and the lead Ramayana illustration is the
existing four-brothers cover.

The homepage document is 17,730 bytes, within the existing 18,000-byte test
budget.

## Live mobile Lighthouse (2026-12-08)

A Lighthouse 12.6.1 mobile run against `https://pathtomoksha.org/` used the
simulated throttling preset. It measured:

| Category or metric | Result |
| --- | ---: |
| Performance | 99 / 100 |
| Accessibility | 100 / 100 |
| Best Practices | 93 / 100 |
| SEO | 92 / 100 |
| First Contentful Paint | 1.64 s |
| Largest Contentful Paint | 1.64 s |
| Total Blocking Time | 0 ms |
| Cumulative Layout Shift | 0 |
| Speed Index | 1.64 s |

These are lab measurements, not real-user field data. Resource transfer sizes
vary with viewport and browser image selection through `srcset`.

Lighthouse could not download `robots.txt` in its run, so its SEO score
includes that audit failure. The file was separately opened successfully in
the browser and served the expected crawler rules and sitemap URL. Cloudflare
Web Analytics also injects a beacon that the site's self-only
`script-src 'self'` Content Security Policy blocks. The policy remains
unchanged; enabling the beacon would require an explicit decision to allow a
third-party script origin.
