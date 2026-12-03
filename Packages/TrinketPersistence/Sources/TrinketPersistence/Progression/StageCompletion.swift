import Foundation
import TrinketContent
import TrinketCore

/// Outcome of an encounter completion call. Completions are idempotent:
/// duplicate deliveries (double-tap, silent retry, deferred flush) report
/// `.alreadyCompleted` and grant nothing further instead of paying twice.
public enum EncounterCompletion: Equatable, Sendable {
    case completed
    case alreadyCompleted
    case unavailable
}

enum StageCompletion {
    static func partyAdjustedEncounterLevel(
        for stage: Stage,
        in chapters: [Chapter] = GameContent.chapters,
        save: PlayerSave,
    ) -> Int {
        EncounterScaling.journey(authoredLevel: EncounterLevelResolver.journeyEnemyLevel(for: stage, in: chapters))
            .resolve(partyAverageLevel: save.roster.activePartyAverageLevel).level
    }

    @discardableResult
    static func complete(
        _ stage: Stage,
        hero: Combatant,
        companion: Combatant,
        rewards: EncounterRewards = .unsettled(.init()),
        in chapters: [Chapter],
        save: inout PlayerSave,
    ) -> EncounterCompletion {
        let claim = claimRewardsIfNeeded(
            for: stage,
            hero: hero,
            companion: companion,
            rewards: rewards,
            save: &save,
        )
        guard !save.journey.isCompleted(stage) else {
            return claim
        }
        save.journey.complete(stage, in: chapters)
        return .completed
    }

    @discardableResult
    static func claimRewardsIfNeeded(
        for stage: Stage,
        hero: Combatant,
        companion: Combatant,
        rewards: EncounterRewards = .unsettled(.init()),
        save: inout PlayerSave,
    ) -> EncounterCompletion {
        guard !save.journey.hasClaimedRewards(for: stage) else {
            return .alreadyCompleted
        }

        let encounterLevel = rewards.encounterLevel(or: partyAdjustedEncounterLevel(for: stage, save: save))
        let isCombat = stage.encounter.isCombat
        var grantsAuthoredItems = false
        let settlement = rewards.resolve { overrides in
            let loot = overrides.resolveLoot(fallbackMaterials: isCombat ? [] : stage.rewards.resolvedMaterials) {
                guard isCombat else { return nil }
                return BattleLootContext(save: save).journey(for: stage, encounterLevel: encounterLevel)
            }
            grantsAuthoredItems = loot.item == nil
            return VictoryRewardApplier.settleVictoryRewards(
                party: (hero, companion),
                encounterLevel: encounterLevel,
                stageGold: isCombat ? loot.gold : stage.rewards.gold,
                battleGold: overrides.battleGold,
                grantsCombatExperience: isCombat,
                materialRewards: loot.materials,
                item: loot.item,
                save: save,
            )
        }
        VictoryRewardApplier.apply(
            settlement, hero: hero, companion: companion, save: &save,
        )
        if isCombat {
            save.contracts.recordVictory(encounterLevel: encounterLevel)
        }
        if grantsAuthoredItems {
            grantAuthoredItems(for: stage, inventory: &save.inventory)
        }

        save.journey.markRewardsClaimed(for: stage)
        return .completed
    }

    private static func grantAuthoredItems(for stage: Stage, inventory: inout PlayerInventoryState) {
        for templateID in stage.rewards.itemTemplateIDs {
            guard let template = GameContent.itemTemplate(matching: templateID) else { continue }
            inventory.addRewardItem(from: template, for: stage)
        }
    }
}
