# Audit proposals and rationale

Current unresolved decisions between audit passes. Run outcomes and review coverage
belong in the handoff/commit/PR; these proposals do not prove that code was reviewed
or remains correct.

Hygiene:

- Entries are terse: one line of summary plus evidence. Start the evidence cell with a linked code identifier from the cited source file.
- Every open proposal states the implementation boundary: the approval-sensitive reason it could not safely ship as a bounded in-pass fix.
- Remove implemented or superseded proposals. If a pointer no longer resolves, check
  whether the owner was renamed/moved and update it when the rationale still applies;
  remove the entry when its subject or reason no longer applies.
- Keep standing rationale with its current owner; do not retain past verdicts as
  permanent allowlists.

## Open proposals

Unresolved decisions under the [shared sizing policy](README.md#right-size-policy).
Defer the sensitive portion while continuing independent authorized work.

| Owning audit | Proposal | Evidence pointer | Implementation boundary | Proposed |
|--------------|----------|------------------|-------------------------|----------|
| Performance playbook | Full `PlayerSave` snapshot on every `performBatchMutation` | [`performBatchMutation`](../../Packages/TrinketPersistence/Sources/TrinketPersistence/PlayerSaveStore+Persistence.swift) and its shared commit path | Measure mutation cost with Instruments before changing the save path. | 2026-08-19 |
| 01 | Grow wallet layouts for larger text | [`TrinketWalletResourcePill`](../../Packages/TrinketDesignSystem/Sources/TrinketDesignSystem/WalletPill.swift) | Player-visible wallet layout needs runtime visual verification at accessibility sizes | 2026-10-20 |
| 09 | Extract the delayed pending-indicator timing/cancellation primitive | [`showsPending`](../../Packages/TrinketFeatureSupport/Sources/TrinketFeatureSupport/Shared/Detail/CategoryBrowseShelf.swift) in CategoryBrowseShelf, [AbilityTierPickerSheet](../../Packages/TrinketFeatureSupport/Sources/TrinketFeatureSupport/Shared/Detail/AbilityTierPickerSheet.swift), [CombatantDetailPane](../../Packages/TrinketFeatureSupport/Sources/TrinketFeatureAdapters/Shared/Detail/CombatantDetailPane.swift), [HomesteadView](../../Trinket/Features/Homestead/HomesteadView.swift), [ContractsBoardView](../../Trinket/Features/Play/Modes/ContractsBoardView.swift) | A shared helper must stay timing/cancellation-only; per-surface triggers, labels, and spinner placement would add ceremony | 2026-10-20 |
| 16 | Add explicit Retry/Back controls to single-choice Mystery reading when its only choice is rejected | [`mysteryChoices`](../../Trinket/Features/Play/Mystery/MysteryEncounterView.swift) and [choice resolution](../../Packages/TrinketAppState/Sources/TrinketAppState/Play/Modes/EncounterPlayMode+Mystery.swift) | Players can already tap the choice again. Dedicated controls need product approval and localized copy. | 2026-10-21 |
| 04 | Stop a temporary store-open failure from replacing real progress with the fallback session's fresh save | [`PendingSaveRecovery`](../../Packages/TrinketPersistence/Sources/TrinketPersistence/PendingSaveRecovery.swift) accepts a fallback record at an equal session generation; the original survives only in `previous.json` | Marking fallback records and choosing to merge, ask, or keep the original changes save recovery and needs product approval | 2026-12-30 |
| 04 | Recover sync after a player deletes the app's iCloud data | [`firstAttachment`](../../Packages/TrinketPersistence/Sources/TrinketPersistence/Cloud/CloudSaveReconciler.swift) throws `missingHead` whenever a linked device has a base, so sync never succeeds again | Re-uploading data the player deleted from iCloud, or detaching the device, is a privacy and product decision | 2026-12-30 |
