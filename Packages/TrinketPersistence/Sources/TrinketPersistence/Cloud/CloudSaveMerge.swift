import Foundation
import TrinketContent
import TrinketCore

/// Reconciles independent save branches within one account and reset epoch.
/// The common ancestor makes resource deltas meaningful; unrelated older saves
/// use the larger balance because their shared rewards cannot be identified.
enum CloudSaveMerge {
    enum Economy {
        case inferred, receipts, actions
    }

    /// One reconciliation decision shared by every save slice.
    struct Branches {
        let incoming: PlayerSave
        let existing: PlayerSave
        let base: PlayerSave?
        let recent: PlayerSave
        let other: PlayerSave
        /// Overlapping claims may describe the same payout on both branches.
        let canCombineIndependentRewards: Bool

        init(incoming: PlayerSave, existing: PlayerSave, base: PlayerSave?, preferIncoming: Bool, economy: Economy) {
            self.incoming = incoming
            self.existing = existing
            self.base = base
            let prefersIncoming = incoming.modifiedAt == existing.modifiedAt
                ? preferIncoming : incoming.modifiedAt > existing.modifiedAt
            recent = prefersIncoming ? incoming : existing
            other = prefersIncoming ? existing : incoming
            canCombineIndependentRewards = economy == .inferred && base != nil
                && !CloudSaveMerge.hasDuplicateClaim(incoming: incoming, existing: existing, base: base)
        }

        func selected<Value: Equatable>(_ value: (PlayerSave) -> Value) -> Value {
            let preferred = value(recent)
            // Only an unchanged preferred field yields to the other branch.
            // Optional fields retain nil as a real value, including in the base.
            guard let base, preferred == value(base) else { return preferred }
            return value(other)
        }
    }

    /// Reconcile only fields changed by this action/gap. Unchanged monotonic
    /// fields must not resurrect an alternative reward from a skipped action.
    static func mergeChanges(
        from before: CloudSaveSnapshot, to after: CloudSaveSnapshot, into existing: PlayerSave,
    ) throws -> PlayerSave {
        let delta = CloudSaveSnapshotDelta(from: before, to: after)
        guard !delta.changes.isEmpty else { return existing }
        let incoming = try delta.applying(to: CloudSaveSnapshot(existing)).restored()
        return try merge(incoming: incoming, existing: existing, base: before.restored(), preferIncoming: true, economy: .actions)
    }

    static func merge(
        incoming: PlayerSave, existing: PlayerSave, base: PlayerSave?, preferIncoming: Bool,
        economy: Economy = .inferred,
    ) -> PlayerSave {
        let branches = Branches(
            incoming: incoming,
            existing: existing,
            base: base,
            preferIncoming: preferIncoming,
            economy: economy,
        )
        var merged = branches.recent
        mergeStarterSelection(into: &merged, from: branches.other)
        if economy == .actions {
            // Action replay owns these fields; structural merge starts with the
            // existing economics instead of inferring and then undoing an award.
            merged.roster.gold = existing.roster.gold
            merged.roster.progressions = existing.roster.progressions
            merged.homestead.resources = existing.homestead.resources
            merged.homestead.rewardRemainders = existing.homestead.rewardRemainders
        }

        mergeJourney(into: &merged, from: branches.other)
        mergeRoster(into: &merged, branches: branches, mergeExperience: economy != .actions)
        mergeSelections(into: &merged, branches: branches)
        mergeInventory(into: &merged, from: branches.other, base: branches.base)
        preserveRecentWeaponPairs(into: &merged, recent: branches.recent, base: branches.base)
        if economy == .inferred {
            mergeEconomy(into: &merged, branches: branches)
        } else {
            merged.homestead.nodeTiers = incoming.homestead.nodeTiers.merging(existing.homestead.nodeTiers, uniquingKeysWith: max)
            merged.homestead.lastProductionAt = max(incoming.homestead.lastProductionAt, existing.homestead.lastProductionAt)
        }
        mergeExploration(into: &merged, branches: branches)
        mergeContracts(into: &merged, branches: branches)
        mergeCorruptionAltarCooldown(into: &merged, branches: branches)
        merged.homestead.wishedTemplateID = ItemWish.validTarget(
            branches.selected(\.homestead.wishedTemplateID), inventory: merged.inventory.items,
        )
        merged.library.merge(branches.other.library)
        LibraryResearchMutation.reconcile(&merged)
        merged.modifiedAt = max(incoming.modifiedAt, existing.modifiedAt)
        return merged
    }

    private static func mergeStarterSelection(into merged: inout PlayerSave, from other: PlayerSave) {
        switch (merged.starterSelection.phase, other.starterSelection.phase) {
        case (_, .complete):
            merged.starterSelection = .complete
        case (.chooseHero, .chooseCompanion):
            merged.starterSelection = other.starterSelection
        default:
            break
        }
    }

    private static func mergeCorruptionAltarCooldown(into merged: inout PlayerSave, branches: Branches) {
        let incoming = branches.incoming.corruptionAltarCooldownRemaining
        let existing = branches.existing.corruptionAltarCooldownRemaining
        if let base = branches.base {
            if hasNewCorruptionAltarCompletion(in: branches.recent, base: base) {
                merged.corruptionAltarCooldownRemaining = branches.recent.corruptionAltarCooldownRemaining
                return
            }
            if hasNewCorruptionAltarCompletion(in: branches.other, base: base) {
                merged.corruptionAltarCooldownRemaining = branches.other.corruptionAltarCooldownRemaining
                return
            }
        }
        if let base = branches.base?.corruptionAltarCooldownRemaining,
           incoming < base, existing < base {
            let shared = min(sharedMysteryCompletionCount(branches: branches), base - incoming, base - existing)
            let completed = SaturatedArithmetic.saturatingAdd(base - incoming, base - existing) - shared
            merged.corruptionAltarCooldownRemaining = max(0, base - completed)
        } else {
            merged.corruptionAltarCooldownRemaining = branches.selected(\.corruptionAltarCooldownRemaining)
        }
    }

    private static func mergeJourney(into merged: inout PlayerSave, from other: PlayerSave) {
        merged.journey.completedStageIDs.formUnion(other.journey.completedStageIDs)
        merged.journey.claimedRewardStageIDs.formUnion(other.journey.claimedRewardStageIDs)
        merged.journey.pinnedMysteryEventIDs.merge(other.journey.pinnedMysteryEventIDs) { current, _ in current }
        merged.journey.mysteryOfferPayloads.merge(other.journey.mysteryOfferPayloads) { current, peer in
            MysteryOfferPersistence.mergedPayload(preferred: current, other: peer) ?? current
        }
        if merged.worldSeed == other.worldSeed {
            for (id, payload) in other.journey.shopPayloads {
                merged.journey.shopPayloads[id] = ShopStockPersistence.mergedPayload(
                    preferred: merged.journey.shopPayloads[id], other: payload,
                )
            }
        }
        if !merged.journey.completedStageIDs.isEmpty,
           let last = GameContent.chapters.reversed().lazy.flatMap({ $0.stages.reversed() })
           .first(where: { merged.journey.completedStageIDs.contains($0.id) }) {
            merged.journey.complete(last, in: GameContent.chapters)
        }
    }

    private static func mergeContracts(into merged: inout PlayerSave, branches: Branches) {
        let offers = ContractDifficulty.allCases.compactMap { difficulty in
            branches.selected { $0.contracts.offer(for: difficulty) }
        }
        merged.contracts = PlayerContractsState(
            offers: offers,
            refreshAvailable: branches.selected(\.contracts.refreshAvailable),
            highestWonEncounterLevel: max(
                branches.incoming.contracts.highestWonEncounterLevel,
                branches.existing.contracts.highestWonEncounterLevel,
            ),
        )
        if branches.incoming.contracts.completedOfferIDs != nil || branches.existing.contracts.completedOfferIDs != nil {
            merged.contracts.completedOfferIDs = (branches.incoming.contracts.completedOfferIDs ?? [])
                .union(branches.existing.contracts.completedOfferIDs ?? [])
        } else {
            merged.contracts.completedOfferIDs = nil
        }
        merged.contracts = merged.contracts.sanitized()
        if !offers.isEmpty {
            merged.contracts.ensureBoard(eligibleModifiers: RewardOwnership(merged.inventory).eligibleModifiers)
        }
    }

    private static func mergeRoster(into merged: inout PlayerSave, branches: Branches, mergeExperience: Bool) {
        let other = branches.other
        merged.roster.unlockedHeroIDs.formUnion(other.roster.unlockedHeroIDs)
        merged.roster.unlockedCompanionIDs.formUnion(other.roster.unlockedCompanionIDs)
        let talentCombatantIDs = Set(branches.incoming.roster.unlockedTalents.keys)
            .union(branches.existing.roster.unlockedTalents.keys)
        for id in talentCombatantIDs {
            let incoming = branches.incoming.roster.unlockedTalents(for: id)
            let existing = branches.existing.roster.unlockedTalents(for: id)
            var talents = incoming.union(existing)
            if let base = branches.base?.roster.unlockedTalents[id] {
                // Reset removes shared purchases; independently purchased talents still survive.
                talents.subtract(base.lazy.filter { !incoming.contains($0) || !existing.contains($0) })
            }
            merged.roster.unlockedTalents[id] = talents.isEmpty ? nil : talents
        }
        guard mergeExperience else { return }
        for (id, progression) in other.roster.progressions {
            if let current = merged.roster.progressions[id] {
                merged.roster.progressions[id] = mergedProgression(
                    branches.incoming.roster.progressions[id], branches.existing.roster.progressions[id],
                    // Recruiting starts at level one with no XP, even when the shared save has no row yet.
                    base: branches.canCombineIndependentRewards ? (branches.base?.roster.progressions[id] ?? .initial) : nil,
                    fallback: maxProgression(current, progression),
                )
            } else {
                merged.roster.progressions[id] = progression
            }
        }
    }

    private static func mergeSelections(into merged: inout PlayerSave, branches: Branches) {
        merged.roster.activeHeroID = branches.selected(\.roster.activeHeroID)
        merged.roster.activeCompanionID = branches.selected(\.roster.activeCompanionID)
        let combatantIDs = Set(branches.recent.roster.equipmentLoadouts.keys)
            .union(branches.other.roster.equipmentLoadouts.keys)
        for id in combatantIDs {
            var slots: [ItemSlot: String] = [:]
            for slot in ItemSlot.allCases {
                slots[slot] = branches.selected { $0.roster.equipmentLoadouts[id]?.itemID(for: slot) }
            }
            merged.roster.equipmentLoadouts[id] = EquipmentLoadout(itemIDsBySlot: slots)
        }
        // Index the recent assignments retained by field selection, then remove
        // conflicting placements in one pass before roster sanitization.
        var preferredAssignments: [String: (ownerID: String, slot: ItemSlot)] = [:]
        for (ownerID, recentLoadout) in branches.recent.roster.equipmentLoadouts {
            for (slot, itemID) in recentLoadout.itemIDsBySlot
                where merged.roster.equipmentLoadouts[ownerID]?.itemID(for: slot) == itemID {
                preferredAssignments[itemID] = (ownerID, slot)
            }
        }
        if !preferredAssignments.isEmpty {
            for (ownerID, loadout) in merged.roster.equipmentLoadouts {
                merged.roster.equipmentLoadouts[ownerID] = EquipmentLoadout(itemIDsBySlot: loadout.itemIDsBySlot.filter { slot, itemID in
                    guard let preferred = preferredAssignments[itemID] else { return true }
                    return preferred.ownerID == ownerID && preferred.slot == slot
                })
            }
        }
        let abilityIDs = Set(branches.recent.roster.abilityLoadouts.keys).union(branches.other.roster.abilityLoadouts.keys)
        for id in abilityIDs {
            guard let combatant = GameContent.combatant(matching: id) else { continue }
            // Resolve absent rows to catalog defaults before comparing independent tier edits.
            merged.roster.abilityLoadouts[id] = AbilityLoadout(
                basic: branches.selected { $0.roster.loadout(for: combatant).basic },
                skill: branches.selected { $0.roster.loadout(for: combatant).skill },
                ultimate: branches.selected { $0.roster.loadout(for: combatant).ultimate },
            )
        }
    }

    private static func preserveRecentWeaponPairs(into merged: inout PlayerSave, recent: PlayerSave, base: PlayerSave?) {
        for (id, recentLoadout) in recent.roster.equipmentLoadouts {
            guard let secondaryID = recentLoadout.itemID(for: .secondaryWeapon),
                  base == nil || base?.roster.equipmentLoadouts[id]?.itemID(for: .secondaryWeapon) != secondaryID,
                  var chosen = merged.roster.equipmentLoadouts[id],
                  chosen.itemID(for: .secondaryWeapon) == secondaryID,
                  let combatant = GameContent.combatant(matching: id),
                  chosen.sanitized(for: combatant, inventory: merged.inventory.items)
                  .itemID(for: .secondaryWeapon) != secondaryID,
                  recentLoadout.sanitized(for: combatant, inventory: merged.inventory.items)
                  .itemID(for: .secondaryWeapon) == secondaryID
            else { continue }
            // The other branch's primary made this newer secondary unusable.
            chosen.itemIDsBySlot[.weapon] = recentLoadout.itemID(for: .weapon)
            // Reclaim the restored primary from any older assignment on another combatant.
            merged.roster.setEquipmentLoadout(chosen, for: combatant)
        }
    }

    private static func mergeExploration(into merged: inout PlayerSave, branches: Branches) {
        let other = branches.other
        for (id, floor) in other.spires.highestClearedFloorBySpireID {
            merged.spires.highestClearedFloorBySpireID[id] = max(
                merged.spires.highestClearedFloorBySpireID[id, default: 0], floor,
            )
        }
        mergeLabyrinth(into: &merged, from: other)
        mergeVoyage(into: &merged, branches: branches)
        ShopStockPersistence.discardOtherWorldVoyageStock(in: &merged)
    }

    private static func preferredVoyage(branches: Branches) -> PlayerVoyageState {
        let peers = [
            (candidate: branches.existing.voyage, other: branches.incoming.voyage),
            (candidate: branches.incoming.voyage, other: branches.existing.voyage),
        ]
        // Retirement outranks a stale active route, before considering the shared base.
        for (candidate, other) in peers where !candidate.isUnreadable {
            if let runID = other.activeRun?.id,
               candidate.completedRunIDs?.contains(runID) == true || candidate.abandonedRunIDs?.contains(runID) == true {
                return candidate
            }
        }
        if let baseRunID = branches.base?.voyage.activeRun?.id {
            for (candidate, other) in peers where !candidate.isUnreadable {
                if other.activeRun?.id == baseRunID, candidate.activeRun?.id != baseRunID {
                    return candidate
                }
            }
        }
        return branches.selected(\.voyage)
    }

    private static func mergeVoyage(into merged: inout PlayerSave, branches: Branches) {
        let selectedVoyage = preferredVoyage(branches: branches)
        let alternateVoyage = selectedVoyage == branches.incoming.voyage
            ? branches.existing.voyage : branches.incoming.voyage
        merged.voyage = selectedVoyage
        var mergeVoyage = alternateVoyage
        if merged.voyage.activeRun?.id == alternateVoyage.activeRun?.id,
           (alternateVoyage.activeRun?.nodes.count(where: \.isCleared) ?? 0)
           > (merged.voyage.activeRun?.nodes.count(where: \.isCleared) ?? 0) {
            merged.voyage = alternateVoyage
            mergeVoyage = selectedVoyage
        }
        if branches.incoming.voyage.completedRunIDs != nil || branches.existing.voyage.completedRunIDs != nil {
            merged.voyage.completedRunIDs = (branches.incoming.voyage.completedRunIDs ?? [])
                .union(branches.existing.voyage.completedRunIDs ?? [])
        }
        if branches.incoming.voyage.abandonedRunIDs != nil || branches.existing.voyage.abandonedRunIDs != nil {
            merged.voyage.abandonedRunIDs = (branches.incoming.voyage.abandonedRunIDs ?? [])
                .union(branches.existing.voyage.abandonedRunIDs ?? [])
        }
        if let run = merged.voyage.activeRun, let otherRun = mergeVoyage.activeRun, run.id == otherRun.id {
            // Both routes replay the same linear encounters. Retain earned totals
            // per resource without paying their shared encounters twice.
            merged.voyage.activeRun?.earnedGold = max(run.earnedGold, otherRun.earnedGold)
            for (resource, amount) in otherRun.earnedMaterials {
                merged.voyage.activeRun?.earnedMaterials[resource] = max(run.earnedMaterials[resource, default: 0], amount)
            }
            for node in otherRun.nodes {
                merged.voyage.updateNode(runID: run.id, nodeID: node.id) { current in
                    current.isCleared = current.isCleared || node.isCleared
                    current.shopPayload = ShopStockPersistence.mergedPayload(
                        preferred: current.shopPayload, other: node.shopPayload,
                    )
                    current.mysteryEventID = current.mysteryEventID ?? node.mysteryEventID
                    current.mysteryOffersPayload = MysteryOfferPersistence.mergedPayload(
                        preferred: current.mysteryOffersPayload, other: node.mysteryOffersPayload,
                    )
                }
            }
        }
    }

    private static func mergeLabyrinth(into merged: inout PlayerSave, from other: PlayerSave) {
        guard merged.labyrinth.worldSeed == other.labyrinth.worldSeed else {
            let currentRank = (merged.labyrinth.currentFloorNumber, merged.labyrinth.nodes.values.count(where: \.isCleared))
            let otherRank = (other.labyrinth.currentFloorNumber, other.labyrinth.nodes.values.count(where: \.isCleared))
            if otherRank.0 > currentRank.0 || (otherRank.0 == currentRank.0 && otherRank.1 > currentRank.1) {
                merged.labyrinth = other.labyrinth
            }
            return
        }
        merged.labyrinth.hasEntered = merged.labyrinth.hasEntered || other.labyrinth.hasEntered
        let existingClusterIDs = Set(merged.labyrinth.clusters.lazy.map(\.id))
        merged.labyrinth.clusters.append(contentsOf: other.labyrinth.clusters.lazy.filter {
            !existingClusterIDs.contains($0.id)
        })
        for (id, node) in other.labyrinth.nodes {
            guard var current = merged.labyrinth.nodes[id] else {
                merged.labyrinth.nodes[id] = node
                continue
            }
            current.isCleared = current.isCleared || node.isCleared
            current.isRevealed = current.isRevealed || node.isRevealed
            for successor in node.outgoingIDs where !current.outgoingIDs.contains(successor) {
                current.outgoingIDs.append(successor)
            }
            current.shopPayload = ShopStockPersistence.mergedPayload(preferred: current.shopPayload, other: node.shopPayload)
            current.mysteryEventID = current.mysteryEventID ?? node.mysteryEventID
            current.mysteryOffersPayload = MysteryOfferPersistence.mergedPayload(
                preferred: current.mysteryOffersPayload, other: node.mysteryOffersPayload,
            )
            merged.labyrinth.nodes[id] = current
        }
    }
}

private extension CloudSaveMerge {
    private static func maxProgression(_ lhs: CombatantProgression, _ rhs: CombatantProgression) -> CombatantProgression {
        if lhs.level != rhs.level {
            return lhs.level > rhs.level ? lhs : rhs
        }
        return lhs.currentXP >= rhs.currentXP ? lhs : rhs
    }

    private static func mergedProgression(
        _ incoming: CombatantProgression?, _ existing: CombatantProgression?,
        base: CombatantProgression?, fallback: CombatantProgression,
    ) -> CombatantProgression {
        guard let incoming, let existing, let base else { return fallback }
        let left = incoming.experienceGained(since: base) ?? 0
        let right = existing.experienceGained(since: base) ?? 0
        return base.addingExperience(left).addingExperience(right)
    }
}

private extension CloudSaveMerge {
    static func mergeInventory(
        into merged: inout PlayerSave, from other: PlayerSave,
        base: PlayerSave?,
    ) {
        let baseByID = Dictionary(
            (base?.inventory.items ?? []).lazy.map { ($0.id, $0) },
            uniquingKeysWith: { first, _ in first },
        )
        if !baseByID.isEmpty {
            let otherByID = Dictionary(
                other.inventory.items.lazy.map { ($0.id, $0) },
                uniquingKeysWith: { first, _ in first },
            )
            merged.inventory.items = merged.inventory.items.compactMap { item in
                guard let original = baseByID[item.id] else { return item }
                // A shared physical item cannot survive its salvage on either device.
                guard let changed = otherByID[item.id] else { return nil }
                return item == original ? changed : item
            }
        }
        guard !other.inventory.items.isEmpty else { return }
        if baseByID.isEmpty {
            InventoryDuplicatePolicy.appendUniqueItems(other.inventory.items, to: &merged.inventory.items)
            return
        }
        let retainedIDs = Set(merged.inventory.items.lazy.map(\.id))
        let candidates = other.inventory.items.lazy.filter {
            baseByID[$0.id] == nil || retainedIDs.contains($0.id)
        }
        InventoryDuplicatePolicy.appendUniqueItems(candidates, to: &merged.inventory.items)
    }
}
