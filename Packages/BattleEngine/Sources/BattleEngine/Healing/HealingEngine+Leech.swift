import Foundation
import TrinketContent
import TrinketCore

private struct LeechRequest {
    let damage: Int
    let sourceActorID: String
    let target: Combatant?
    let blockedAmount: Int
    let naturalBleedTick: Bool
    let abilityHasLeech: Bool
    let criticalAttack: Bool
    let attackHit: Bool
    let damageKeyword: Keyword?
}

private struct QualifiedLeech {
    let actor: Combatant
    let profile: CombatModifierProfile
    let baseDamage: Int
    let rate: Double
}

package extension HealingEngine {
    static func grantsLeech(
        to actor: CombatantRuntime,
        keyword damageKeyword: Keyword?,
        criticalAttack: Bool,
        attackHit: Bool,
        in context: BattleState,
    ) -> Bool {
        let profile = context.modifiers(for: actor.id)
        let triggers = profile.triggers
        if attackHit, triggers.borrowedLife, context.roster.isDeathsDoorActive(for: actor.combatant) {
            return true
        }
        switch damageKeyword {
        case .freeze:
            return triggers.freezeDamageLeech
        case .poison:
            return attackHit && triggers.poisonAttackLeech || criticalAttack && triggers.poisonCriticalHasLeech
        case .burn:
            return triggers.burnDamageLeech || attackHit && context.resolution.grantsBurnAttackLeech(to: actor.id)
                || triggers.undyingEmber && context.roster.isDeathsDoorActive(for: actor.combatant)
        case .bleed:
            return triggers.bleedDamageLeech || criticalAttack && triggers.bleedCriticalHasLeech
                || attackHit && actor.currentHealth > 0 && actor.maxHealth > 0
                && Double(actor.currentHealth) / Double(actor.maxHealth) < triggers.bleedAttackLeechBelowHealthThreshold
        case .physical:
            return attackHit && actor.currentHealth > 0 && actor.isBelowHalfHealth
                && triggers.physicalAttackLeechBelowHalfHealth
        default:
            return false
        }
    }

    static func leechFromDamage(
        _ damage: Int,
        sourceActorID: String,
        target: Combatant? = nil,
        blockedAmount: Int = 0,
        naturalBleedTick: Bool = false,
        abilityHasLeech: Bool = false,
        criticalAttack: Bool = false,
        attackHit: Bool = false,
        damageKeyword: Keyword? = nil,
        in context: inout BattleState,
    ) async -> CombatOutcome {
        let request = LeechRequest(
            damage: damage,
            sourceActorID: sourceActorID,
            target: target,
            blockedAmount: blockedAmount,
            naturalBleedTick: naturalBleedTick,
            abilityHasLeech: abilityHasLeech,
            criticalAttack: criticalAttack,
            attackHit: attackHit,
            damageKeyword: damageKeyword,
        )
        guard let leech = qualifyLeech(request, in: &context) else { return .empty }
        let restored = scaledLeechAmount(for: leech, target: target, in: context)
        guard restored > 0 else { return .empty }

        let preHealth = context.roster.health(for: leech.actor)
        let maxHealth = context.roster.maxHealth(for: leech.actor)
        let healing = await resolveHealing(
            HealRequest(
                amount: restored,
                target: leech.actor,
                sourceActorID: sourceActorID,
                origin: .leech,
                logAs: .silent,
            ),
            in: &context,
        )
        await resolveLeechOverflow(healing.allocation.remaining, for: leech, request: request, in: &context)
        guard healing.didLeech else { return healing.combatOutcome }

        let actualRestored = healing.directRestoration
        applySelfLeechRewards(
            restored: actualRestored,
            preHealth: preHealth,
            maxHealth: maxHealth,
            leech: leech,
            isCritical: healing.isCritical,
            in: &context,
        )
        await applyAllyLeechSharing(restored: actualRestored, leech: leech, in: &context)
        await CombatTriggerEngine.afterLeech(by: leech.actor, target: target, in: &context)
        return healing.combatOutcome
    }

    static func shareLeechWithAlly(
        restored: Int,
        source: Combatant,
        in context: inout BattleState,
    ) async {
        // Symbiosis follows its wearer; companion-only talent shares keep their
        // separate rules above. Resolved shares never fund another Leech share.
        let ally = source.role == .hero ? context.roster.companion : context.roster.hero
        let percent = min(max(context.modifiers(for: source.id).triggers.companionLeechSharePercent, 0), 1)
        guard context.roster.health(for: source) > 0, restored > 0,
              percent > 0,
              ally.isAlive
        else { return }
        let share = CombatRounding.scaled(restored, multiplier: percent)
        guard share > 0 else { return }
        await resolveSharedLeechHeal(
            share,
            to: ally.combatant,
            sourceActorID: source.id,
            logAs: .instantHeal(
                source: .init(source),
                abilityName: CombatTriggerEngine.triggerAbilityName(
                    .companionLeechSharePercent, for: source,
                    fallback: "Symbiosis", in: context,
                ),
                keyword: .health,
            ),
            in: &context,
        )
    }

    // MARK: - Leech pipeline phases

    private static func qualifyLeech(
        _ request: LeechRequest,
        in context: inout BattleState,
    ) -> QualifiedLeech? {
        guard context.resolution.depth(.leechOverflowGold) == 0,
              let actor = context.roster.combatant(for: request.sourceActorID),
              context.roster.health(for: actor.combatant) > 0
        else { return nil }
        if let target = request.target {
            let targetTriggers = context.modifiers(for: target.id).triggers
            guard !targetTriggers.cannotBeLeeched,
                  !(actor.role == .enemy && targetTriggers.enemyCannotLeechFromTarget)
            else { return nil }
        }

        let profile = context.modifiers(for: request.sourceActorID)
        var baseDamage = request.damage
        if profile.triggers.leechOnBlockDamage, request.blockedAmount > 0 {
            baseDamage = SaturatedArithmetic.saturatingAdd(baseDamage, request.blockedAmount)
        }
        guard baseDamage > 0 else { return nil }

        var rate = resolveBaseLeechRate(for: actor, request: request, profile: profile, in: &context)
        let naturalBleedRate = request.naturalBleedTick && request.damage > 0 ? profile.triggers.naturalBleedLeechPercent : 0
        if naturalBleedRate > rate {
            rate = naturalBleedRate
            baseDamage = request.damage
        }
        guard rate > 0 else { return nil }

        rate += profile.leechGainedBonus
        if let target = request.target, profile.triggers.leechPercentVsLowHealthEnemies > 0,
           context.roster.maxHealth(for: target) > 0,
           context.roster.isBelowHalfHealth(for: target) {
            rate += profile.triggers.leechPercentVsLowHealthEnemies
        }
        return QualifiedLeech(actor: actor.combatant, profile: profile, baseDamage: baseDamage, rate: rate)
    }

    private static func resolveBaseLeechRate(
        for actor: CombatantRuntime,
        request: LeechRequest,
        profile: CombatModifierProfile,
        in context: inout BattleState,
    ) -> Double {
        var rate = request.abilityHasLeech ? Effect.abilityLeechPercent : 0
        let keywordGrantsLeech = grantsLeech(
            to: actor, keyword: request.damageKeyword, criticalAttack: request.criticalAttack,
            attackHit: request.attackHit, in: context,
        )
        if rate == 0, keywordGrantsLeech {
            rate = Effect.abilityLeechPercent
        }
        if request.attackHit {
            rate = max(rate, profile.triggers.attackLeechPercent)
        }
        let typedChance: Double = switch request.damageKeyword {
        case .poison: profile.triggers.poisonDamageLeechChancePercent
        case .freeze: profile.triggers.freezeDamageLeechChancePercent
        default: 0
        }
        if rate == 0,
           BattleChance.succeeds(probability: min(1, profile.triggers.leechChancePercent + typedChance), using: &context.rng) {
            rate = Effect.abilityLeechPercent
        }
        if rate == 0, request.attackHit, actor.role == .hero, context.roster.companion.isAlive,
           context.companionModifiers.triggers.allyAttackLeechChancePercent > 0,
           context.claimTalentAbility(.packBloodlust, actorID: request.sourceActorID),
           BattleChance.succeeds(
               probability: context.companionModifiers.triggers.allyAttackLeechChancePercent,
               using: &context.rng,
           ) {
            rate = Effect.abilityLeechPercent
        }
        return rate
    }

    private static func scaledLeechAmount(
        for leech: QualifiedLeech,
        target: Combatant?,
        in context: BattleState,
    ) -> Int {
        let triggers = leech.profile.triggers
        var restored = CombatRounding.scaled(leech.baseDamage, multiplier: leech.rate)
        restored = SaturatedArithmetic.saturatingAdd(restored, leech.profile.leechHealingBonus)

        if let target {
            let targetBelowHalf = context.roster.isBelowHalfHealth(for: target)
            let targetStunned = context.roster.hasControlStatus(for: target, keyword: .stun)
            if triggers.leechBonusHealVsLowHealthEnemies > 0, context.roster.maxHealth(for: target) > 0, targetBelowHalf {
                restored = SaturatedArithmetic.saturatingAdd(restored, triggers.leechBonusHealVsLowHealthEnemies)
            }
            if triggers.leechBonusHealVsStunned > 0, targetStunned {
                restored = SaturatedArithmetic.saturatingAdd(restored, triggers.leechBonusHealVsStunned)
            }
            if context.roster.isBelowHalfHealth(for: leech.actor), targetStunned {
                restored = SaturatedArithmetic.saturatingAdd(restored, triggers.leechHealVsStunnedBelowHalfFlat)
            }
        }

        restored = CombatRounding.scaled(restored, multiplier: 1 + leech.profile.leechHealingPercent)
        if let target {
            restored = applyTargetLeechMultipliers(restored, triggers: triggers, target: target, in: context)
        }
        if context.roster.runtime(for: leech.actor)?.currentMana == 0, triggers.darkRecoveryMultiplier > 1 {
            restored = CombatRounding.scaled(restored, multiplier: triggers.darkRecoveryMultiplier)
        }
        return restored
    }

    private static func applyTargetLeechMultipliers(
        _ amount: Int,
        triggers: CombatTraitTriggers,
        target: Combatant,
        in context: BattleState,
    ) -> Int {
        var restored = amount
        let hasPoison = context.roster.hasAffliction(.poison, on: target)
        let hasBleed = context.roster.hasAffliction(.bleed, on: target)
        if triggers.leechHealingVsAfflictedMultiplier > 1, hasPoison || hasBleed {
            restored = CombatRounding.scaled(restored, multiplier: triggers.leechHealingVsAfflictedMultiplier)
        }
        if hasBleed, triggers.leechHealingVsBleedingMultiplier > 1 {
            restored = CombatRounding.scaled(restored, multiplier: triggers.leechHealingVsBleedingMultiplier)
        }
        if context.roster.isBelowHalfHealth(for: target) {
            restored = CombatRounding.scaled(restored, multiplier: triggers.leechHealingVsLowEnemyHealthMultiplier)
        }
        if hasPoison {
            restored = CombatRounding.scaled(restored, multiplier: triggers.leechHealingVsPoisonedMultiplier)
        }
        return restored
    }

    private static func resolveLeechOverflow(
        _ overflow: Int,
        for leech: QualifiedLeech,
        request: LeechRequest,
        in context: inout BattleState,
    ) async {
        let redTemperBlock = request.attackHit && request.target?.role == .enemy
            ? CombatTriggerEngine.afterRedTemperOverheal(overflow, by: leech.actor, in: &context)
            : 0
        let unspentOverflow = max(0, overflow - redTemperBlock)
        let triggers = leech.profile.triggers
        let goldChance = triggers.excessLeechHealthToGoldChancePercent > 0
            ? triggers.excessLeechHealthToGoldChancePercent
            : (triggers.excessLeechHealthToGold ? 0.10 : 0)
        if unspentOverflow > 0,
           BattleChance.succeeds(probability: goldChance, using: &context.rng) {
            _ = await context.grantGold(
                unspentOverflow, to: leech.actor, abilityName: "Flawless Bounty",
                isLeechOverflow: true,
            )
        }
    }

    private static func applySelfLeechRewards(
        restored: Int,
        preHealth: Int,
        maxHealth: Int,
        leech: QualifiedLeech,
        isCritical: Bool,
        in context: inout BattleState,
    ) {
        guard restored > 0 else { return }
        if context.roster.health(for: leech.actor) > 0 {
            applySurvivingSelfLeechRewards(
                restored: restored, preHealth: preHealth, maxHealth: maxHealth, leech: leech, in: &context,
            )
        }
        context.nextEvent(
            kind: .effect(.leechHeal),
            source: .init(leech.actor),
            abilityName: "Leech",
            target: leech.actor,
            amount: restored,
            keyword: .leech,
            isCritical: isCritical,
        )
    }

    private static func applySurvivingSelfLeechRewards(
        restored: Int,
        preHealth: Int,
        maxHealth: Int,
        leech: QualifiedLeech,
        in context: inout BattleState,
    ) {
        let actor = leech.actor
        let triggers = leech.profile.triggers
        if triggers.leechBlockChancePercent > 0,
           BattleChance.succeeds(probability: triggers.leechBlockChancePercent, using: &context.rng) {
            context.applyBlockGain(
                restored,
                to: actor,
                source: actor,
                abilityName: CombatTriggerEngine.triggerAbilityName(
                    .leechBlockChancePercent, for: actor, fallback: "Bloodward", in: context,
                ),
                amountBasis: .resolved,
            )
        }
        if triggers.leechThornsWithoutThorns > 0,
           !context.roster.activeEffects(for: actor).contains(where: {
               $0.effect.kind == .thorns && ($0.effect.potency ?? 0) > 0
           }),
           context.insertEffect(
               .thorns(triggers.leechThornsWithoutThorns),
               to: actor, sourceID: actor.id, remainingTurns: 0,
               replacing: { $0.kind == .thorns },
           ) {
            context.nextEvent(
                kind: .effect(.thornsApplied),
                source: .init(actor),
                abilityName: CombatTriggerEngine.triggerAbilityName(
                    .leechThornsWithoutThorns, for: actor, fallback: "Bloodroot", in: context,
                ),
                target: actor, amount: triggers.leechThornsWithoutThorns, keyword: .thorns,
            )
        }
        if preHealth < maxHealth,
           context.roster.health(for: actor) >= maxHealth,
           triggers.leechToFullNextAttackBonus > 0 {
            let bonus = max(
                context.roster.runtime(for: actor)?.talents.pending.attackBonusOnFullHealth?.value ?? 0,
                triggers.leechToFullNextAttackBonus,
            )
            context.prepareAttackBonus(bonus, \.attackBonusOnFullHealth, for: actor)
        }
        if HealthThreshold.isBelowHalf(preHealth, maximum: maxHealth),
           triggers.leechBlockBelowHalf {
            context.applyBlockGain(
                restored,
                to: actor,
                source: actor,
                abilityName: "Soul Ward",
                amountBasis: .resolved,
            )
        }
    }

    private static func applyAllyLeechSharing(
        restored: Int,
        leech: QualifiedLeech,
        in context: inout BattleState,
    ) async {
        let actor = leech.actor
        if actor.role != .enemy {
            await Self.shareLeechWithAlly(restored: restored, source: actor, in: &context)
        }
        guard actor.role == .companion else { return }
        let triggers = leech.profile.triggers
        func canShareWithHero(_ context: BattleState) -> Bool {
            context.roster.health(for: actor) > 0 && context.roster.hero.isAlive
        }
        if canShareWithHero(context), triggers.leechSharesToHeroPercent > 0 {
            let share = CombatRounding.scaled(
                restored,
                multiplier: min(1, max(0, triggers.leechSharesToHeroPercent)),
            )
            if share > 0 {
                await resolveSharedLeechHeal(share, to: context.roster.hero.combatant, sourceActorID: actor.id, in: &context)
            }
        }
        if canShareWithHero(context), restored > 0, triggers.firstLeechRestorationShareAlly,
           context.claimHeroTalent(.soulSharing, actorID: actor.id) {
            await resolveSharedLeechHeal(restored, to: context.roster.hero.combatant, sourceActorID: actor.id, in: &context)
        }
        if canShareWithHero(context), triggers.onCompanionLeechRestoreHeroMana > 0 {
            await context.restoreManaEmitting(
                triggers.onCompanionLeechRestoreHeroMana,
                to: context.roster.hero.combatant,
                abilityName: "Vitality Infusion",
            )
        }
    }

    private static func resolveSharedLeechHeal(
        _ amount: Int,
        to target: Combatant,
        sourceActorID: String,
        logAs: HealLogPolicy = .silent,
        in context: inout BattleState,
    ) async {
        var request = HealRequest(amount: amount, target: target, sourceActorID: sourceActorID, logAs: logAs)
        request.amountBasis = .resolved
        _ = await Self.resolveHeal(request, in: &context)
    }
}
