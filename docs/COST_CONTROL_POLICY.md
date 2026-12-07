# Cost control policy

The deployment budget is exactly ₹0 / $0 in additional expenditure. Use only
the existing GitHub public repository, standard hosted runners, open-source
build tools, and Cloudflare resources whose free eligibility has been verified
for the configured production account.

- Do not upgrade, start a trial, enable automatic conversion, add a payment
  method, or provision a paid or metered product for this project.
- Keep Actions on standard hosted runners. Avoid unnecessary artifacts and
  caches; do not rely on an alert as a charge-prevention control.
- Keep Cloudflare static-first. Do not add paid Workers, storage, databases,
  analytics, APIs, or monitoring.
- Before a production merge, verify the actual account/plan, applicable quotas,
  and overage behavior in the account referenced by `wrangler.toml`.
- If free eligibility or exposure cannot be established, do not merge a change
  that triggers deployment. Record the missing evidence and continue only with
  local, non-billable work.

Report billing facts only when supported by account evidence. A public GitHub
repository establishes access to standard hosted runners under GitHub's public
repository policy; it does not establish Cloudflare account or Workers billing
status.
