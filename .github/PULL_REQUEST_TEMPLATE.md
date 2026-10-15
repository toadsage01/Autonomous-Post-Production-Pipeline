<!-- PR template: all sections are checked by scripts/ci/policy_gate.py. Missing sections fail CI. -->

## Summary

<!-- What changed and why. One paragraph, plain language. -->

Linked issue: #N (one issue = one session = one PR)

## Out-of-scope

<!-- What this PR deliberately does NOT touch. Anti-scope-creep section — required even if "none". -->

## Dependency justification

<!-- For EVERY new dependency: why this package, why this source is trusted, what it replaces. "None" if no deps added. Auto-checked: dep file changes require this to be non-empty. -->

## Secondary model verification

<!-- Paste/summarize the external check (Claude / web research / docs) of this change's approach, or state honestly why it was not possible. Logged in research/review-log.md. -->

## Risk and rollback

<!-- What breaks if this is wrong; exact rollback steps (must match workspace run contract). -->

## Evidence

<!-- CI check links, log excerpts, benchmark outputs. -->

## Bookkeeping

- [ ] `HANDOFF.md` updated (mandatory)
- [ ] `DECISIONS/` ADR added/updated if architecture paths changed (or PR labeled `decision-exempt`)
- [ ] All commits authored+committed as `Manas Ranjan <iammanas17@gmail.com>`, no Co-Authored-By trailers
