# Disaster recovery

The GitHub repository is the authoritative production source. Use the offline
Git bundle and independent working-tree snapshot for recovery of repository
history and local-only work respectively. Keep authentication state and tokens
out of both copies. Recreate account-side DNS, Worker, GitHub secret, and access
settings from the authorized provider dashboards; they are not source files.

Restore Git history into a new directory and run `git fsck --full` before using
it. Restore a working-tree snapshot into a separate directory, install
`requirements-build.txt`, run the static build, unit tests, and browser suite,
then compare results before treating it as the active checkout. Build output in
`dist/` and optimized images are reproducible from source.

For a production incident, follow [`ROLLBACK.md`](ROLLBACK.md). Use an ordinary
reviewed Git revert and the established GitHub Actions deployment path. Do not
rewrite shared history or expose provider credentials.
