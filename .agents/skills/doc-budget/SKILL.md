---
name: doc-budget
description: Add or repair checker directives and suppression reasons in authored Swift. Use for toolchain/checker annotations or suppression failures, not ordinary explanatory comments.
---

# Checker directives

Keep ordinary comments brief and reserved for non-obvious invariants or why a
constraint exists; never narrate what the code already says. This skill is only
for toolchain directives and checker suppressions.

Before adding a suppression, check whether a small code change removes the
violation cleanly. When a directive or narrow suppression is genuinely needed,
use the accepted format and keep the rationale specific to the site—especially
the actual concurrency invariant or synchronization reason:

- Concurrency escape (`@unchecked Sendable`, `nonisolated(unsafe)`): `// Concurrency-Safety: <reason>`
- SwiftLint disable: `// swiftlint:disable[:next|:this] <rule> - <reason>`
- Policy checks (`EntropyCheck`, `TestSleepCheck`, `PersistenceCheck`, `ConcurrencyCheck`, `ArtworkWorkingSetCheck`, `FailurePresentationCheck`, `EnvNamingCheck`, `ObservationBoundaryCheck`, `ExclusivityCheck`, `UIStyleCheck`): `// <Check>: allow - <reason>`

Rules and exact patterns live in
[Scripts/internal/mechanical_policy.py](../../../Scripts/internal/mechanical_policy.py)
and `Scripts/check-ui-style.py`. Verify the change through the routed style check.
