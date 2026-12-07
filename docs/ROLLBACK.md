# Rollback

Use the last known-good production commit and the same GitHub Actions deployment
path. Keep the rollback on GitHub so the production state remains auditable.

1. Identify the last commit whose deployment and live checks succeeded. Record
   its SHA and workflow/deployment identifiers.
2. Revert the faulty production commit on a reviewed branch (or prepare a
   corrective commit that restores the known-good files). Do not force-push or
   rewrite shared history.
3. Run the normal build, unit, and browser checks. Review the resulting diff.
4. Merge through the repository's normal review policy. The push to `main`
   triggers the established serialized deploy job.
5. Confirm the rollback commit's run and Cloudflare deployment succeeded, then
   verify HTTPS, homepage, scripture deep links, reader controls, assets, and
   404 behavior.
6. Preserve the incident evidence and follow with a corrective release.

If the configured account, plan, or zero-cost eligibility is uncertain, do not
trigger a rollback deploy until that financial and account boundary is verified.
Use Cloudflare's existing deployment/version controls only when their use is
verified free and authorized for the production account.
