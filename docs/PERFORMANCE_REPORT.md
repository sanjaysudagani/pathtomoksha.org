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

The homepage document is 17,730 bytes, within the existing 18,000-byte test budget. The public image resource selection and file inventory
are build measurements. Lighthouse mobile performance/accessibility scores,
real-user LCP/INP/CLS, and network transfer sizes have not been measured and are
not claimed. Use Lighthouse or field data before making user-experience timing
claims; `srcset` means actual image bytes depend on viewport and browser
selection.
