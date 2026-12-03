import TrinketContent
import TrinketCore

extension UniqueCombatEngine {
    private static let archeryCardIDs: Set<String> = [
        Ability.fireArrow.id, Ability.iceShot.id, Ability.venomArrow.id, Ability.bountyShot.id, Ability.astralArrow.id,
    ]

    static func canDealPhysicalDamage(_ ability: Ability) -> Bool {
        func includesPhysical(_ operations: [AbilityOperation]) -> Bool {
            operations.contains { $0.damageKeyword == .physical }
        }
        if let branches = ability.outcomeBranches, !branches.isEmpty {
            return branches.contains { includesPhysical($0.operations) }
        }
        return includesPhysical(ability.operations) || ability.conditionalOutcome.map { includesPhysical($0.operations) } == true
    }

    static func applyExpansionDamage(to hit: inout DamageResolutionState, in context: inout BattleState) {
        guard hit.options.isAttackHit, hit.amount > 0, hit.combatant.role == .enemy,
              let source = hit.partySource(in: context) else { return }
        let triggers = context.modifiers(for: source.id).triggers
        var bonus = 0
        switch hit.damageKeyword {
        case .physical:
            if triggers.physicalAttackBleedPotencyPercent > 0 {
                let bleed = context.roster.enemy.activeEffects.reduce(0) { sum, active in
                    guard active.effect.kind == .bleed else { return sum }
                    return SaturatedArithmetic.saturatingAdd(sum, active.effect.potency ?? 0)
                }
                bonus = CombatRounding.scaled(bleed, multiplier: triggers.physicalAttackBleedPotencyPercent)
            }
        case .stun where triggers.stunConvertsFreezeBuildup && hit.options.isCardAttack:
            context.roster.mutateEffects(for: hit.combatant) { effects in
                guard let index = effects.firstIndex(where: { $0.keyword == .freeze && $0.effect.kind == .controlMeter }),
                      let meter = effects[index].effect.controlMeterValues,
                      !effects.contains(where: { $0.keyword == .freeze && $0.effect.isActionSkipPending }) else { return }
                bonus = meter.amount / 2 + meter.amount % 2
                if meter.amount == bonus {
                    effects.remove(at: index)
                } else {
                    effects[index].effect = .controlMeter(.freeze, meter.amount - bonus, meter.threshold)
                }
            }
        case .poison where triggers.poisonAttackThornsPercent > 0 && hit.options.isCardAttack:
            let thorns = source.activeEffects.first { $0.effect.kind == .thorns }?.effect.potency ?? 0
            bonus = CombatRounding.scaled(thorns, multiplier: triggers.poisonAttackThornsPercent)
        default: break
        }
        if hit.options.isCardAttack, source.isAlive,
           let facts = context.resolution.actionOutcome, archeryCardIDs.contains(facts.originalAbility.id) {
            let partner = source.role == .hero ? context.roster.companion : context.roster.hero
            if partner.isAlive {
                bonus = SaturatedArithmetic.saturatingAdd(bonus, triggers.rangedPartnerAttackBonus)
                bonus = SaturatedArithmetic.saturatingAdd(bonus, context.modifiers(for: partner.id).triggers.rangedPartnerAttackBonus)
            }
        }
        hit.remaining = SaturatedArithmetic.saturatingAdd(hit.remaining, bonus)
        if hit.damageKeyword == .physical, hit.options.isOrdinaryUniqueCardDamage,
           let multiplier = context.uniques.card?.solePhysicalBonus, multiplier > 0 {
            hit.remaining = CombatRounding.scaled(hit.remaining, multiplier: 1 + multiplier)
        }
        if triggers.leechAttackBonusBelowHalf > 0, source.isBelowHalfHealth,
           !context.modifiers(for: hit.combatant.id).triggers.cannotBeLeeched,
           hit.hasGuaranteedAttackLeech(in: context) || HealingEngine.grantsLeech(
               to: source, keyword: hit.damageKeyword, criticalAttack: hit.isCritical, attackHit: true, in: context,
           ) {
            hit.remaining = CombatRounding.scaled(hit.remaining, multiplier: 1 + triggers.leechAttackBonusBelowHalf)
        }
    }

    static func applyExpansionHitRewards(_ hit: CommittedDamage, in context: inout BattleState) async {
        guard hit.options.isAttackHit, hit.combatant.role == .enemy,
              let source = hit.partySource(in: context), source.isAlive else { return }
        let triggers = context.modifiers(for: source.id).triggers
        if hit.options.isCardAttack, hit.damageKeyword == .physical, hit.blockedAmount > 0,
           triggers.blockedPhysicalGrantsThornsPercent > 0 {
            CombatTriggerEngine.heroTalentThorns(
                to: source.combatant, source: source.combatant,
                amount: CombatRounding.scaled(hit.blockedAmount, multiplier: triggers.blockedPhysicalGrantsThornsPercent),
                name: "Bramblewake", in: &context,
            )
        }
        if hit.damageKeyword == .holy, hit.healthLost > 0, triggers.fullHealthHolyHitCleanse,
           source.currentHealth == source.maxHealth {
            await CombatTriggerEngine.performRandomCleanses(
                source: source.combatant, target: source.combatant, count: 1, abilityName: "The Pilgrim’s Vow", in: &context,
            )
        }
    }

    static func quenchBurnID(for keyword: Keyword, sourceID: String?, in context: BattleState) -> Int? {
        guard keyword == .freeze, let sourceID, context.modifiers(for: sourceID).triggers.burnTickOnFreeze else { return nil }
        return context.roster.enemy.activeEffects.first { $0.effect.kind == .burn }?.id
    }

    static func quenchBurn(_ id: Int, sourceID: String, in context: inout BattleState) async {
        guard !context.isBattleOver,
              context.roster.combatant(for: sourceID)?.isAlive == true,
              let burn = context.roster.enemy.activeEffects.first(where: { $0.id == id && $0.effect.kind == .burn }) else { return }
        await EffectHandlers.advanceDecayingDoT(burn, on: context.enemy, extraSingleTick: true, in: &context)
    }
}
