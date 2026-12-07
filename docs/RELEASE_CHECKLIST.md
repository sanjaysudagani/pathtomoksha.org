# Release checklist

## Source and content

- [ ] Release commit is based on current `main`; the full diff is reviewed.
- [ ] Existing published scripture records and canonical routes are preserved.
- [ ] Every new source, translation, image, and archive has documented
      redistribution permission and provenance.
- [ ] No private checkpoints, credentials, local databases, unpublished source
      dumps, model files, or temporary artifacts are included.
- [ ] Editorial completeness and review status are represented accurately.

## Build and quality

- [ ] Static build succeeds and output count/size is recorded.
- [ ] Unit tests pass.
- [ ] Browser tests pass at supported desktop/mobile sizes and reader controls
      remain usable.
- [ ] Accessibility, metadata, sitemap, robots, internal links, and 404 are
      checked.
- [ ] Release isolation and secret scans pass.

## Infrastructure and release

- [ ] Correct Cloudflare account and `path-to-moksha` Worker are verified.
- [ ] Workers plan, quotas, overage behavior, and zero-cost eligibility are
      verified for that account.
- [ ] Domain route/custom-domain mapping and TLS are verified.
- [ ] Deployment secret is present in GitHub and scoped appropriately; its
      value is never exposed.
- [ ] First deployment token can create `path-to-moksha` and its apex custom
      domain using Workers Admin plus Workers Routes Write for this zone; narrow
      the token to the existing Worker after provisioning. No billing scope is
      required for deployment.
- [ ] Required reviews and checks pass; no protection is bypassed.
- [ ] Main push triggers the verified GitHub Actions workflow.
- [ ] Cloudflare deployment identifier/version is recorded.
- [ ] Live site and key reader routes are checked over HTTPS.
- [ ] Known-good rollback SHA and rollback procedure are available.
- [ ] Added subscriptions and expenditure remain zero, based on available
      account evidence.
