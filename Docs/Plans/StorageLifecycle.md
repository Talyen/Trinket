---
type: execution-plan
status: active
created: 2026-10-27
updated: 2026-12-03
expires: 2026-11-10
---

# Storage lifecycle

## Objective and boundaries

Finish safe storage cleanup while preserving active or unknown work, artwork
masters, and explicitly kept evidence. Current release and evidence lifetimes
are owned by [output retention](../../Scripts/Reference.md#output-retention).
Player-resource changes remain outside this plan.

## Remaining protected state

- [ ] Locate and verify the backups for builds 58 and 65. The storage report
  could not validate their authoritative archives on December 3. Preserve their
  working files and receipts while recovery is unresolved.
- [ ] Preserve the 29 created-stage build-number reservations. None records an
  archive or IPA; build 49 also retains an archive result. Missing command logs
  prevent determining all outcomes from local evidence. Build 44 has no located
  local archive backup, but Apple's read-only check reports its symbols present.
  Four other ready builds now link to verified existing local backups.
- [ ] Assess old integrated worktrees only when their owners have finished and
  inactivity is provable. A clean tree and ancestor relationship do not establish
  that a retained checkout is no longer needed; do not poll or alter other chats.
- [ ] Revisit eligible duplicate evidence after its retention window and once no
  active or explicitly kept owner remains. Apply the current evidence policy;
  byte equality alone does not establish physical savings.

Use [the isolated workflow](../../AGENTS.md#workspace-and-workflow),
[output retention](../../Scripts/Reference.md#output-retention) and
[verification policy](../Platform/Verification.md). Retain this plan until the
remaining ownership and release-state questions are resolved.
