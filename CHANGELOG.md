# Changelog

## Unreleased

- Remove the incorrect Ramayana artwork and use the existing four-brothers
  cover throughout the homepage, Rāmāyaṇa landing page, and Purāṇa gallery.
- Generate bounded responsive WebP cover variants at build time, retain source
  originals, and stage only optimized public images with cache headers.
- Pin the Pillow build dependency and add image optimization, design, and
  measured performance documentation.

- Serialize GitHub Actions production deploy jobs to avoid concurrent Worker
  releases.
- Update the production Cloudflare account ID to the user's permanent account.
- Refresh contextual word meanings for 18,432 Rāmāyaṇa passages while preserving
  their existing first-pass review status and unchanged source text, IAST, and
  English translation.
- Exclude the internal Markandeya translation-memory database and progress
  checkpoints from the public source package.
- Document the zero-cost deployment gate, free-tier capacity evidence,
  release checks, and GitHub-based rollback procedure.
