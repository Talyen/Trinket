import TrinketContent
import TrinketCore

/// The original damage type and any equipment-shared type qualify independently.
struct DamageKeywords {
    let primary: Keyword?
    let shared: Keyword?

    init(_ primary: Keyword?, triggers: CombatTraitTriggers) {
        self.primary = primary
        shared = switch primary {
        case .holy where triggers.physicalBonusesApplyToHoly: .physical
        case .burn where triggers.burnAndBleedShareDamageBonuses: .bleed
        case .bleed where triggers.burnAndBleedShareDamageBonuses: .burn
        default: nil
        }
    }

    func contains(_ keyword: Keyword) -> Bool {
        primary == keyword || shared == keyword
    }
}

extension UniqueCombatEngine {
    static func prepareDamage(_ request: DamageRequest, in context: inout BattleState) -> DamageRequest {
        guard !request.options.isHealthCost, let sourceID = request.sourceActorID,
              isOrdinaryAction(actorID: sourceID, in: context) else { return request }
        var prepared = request
        if request.options.isAttackHit, request.amount > 0, request.target.role == .enemy,
           let actor = context.roster.combatant(for: sourceID),
           let owner = context.roster.participant(for: actor.combatant),
           context.roster[owner].uniques.patientEdgeReady == true {
            prepared.options.guaranteedCritical = true
            context.roster[owner].uniques.patientEdgeReady = false
        }
        if request.keyword == .holy, request.target.role == .enemy, request.options.isOrdinaryUniqueCardDamage,
           context.roster.combatant(for: sourceID)?.uniques.holyCriticalReady == true {
            prepared.options.guaranteedCritical = true
        }
        if context.uniques.card?.guaranteedCritical == true {
            prepared.options.guaranteedCritical = true
        }
        prepared.options = prepared.options.capturingCardRepeat(context.uniques.card?.repeatDamage == true)
        if request.target.role == .enemy, request.amount > 0 {
            prepared.options.partnerFirstAttackBonus = context.uniques.card?.attackBonus ?? 0
            context.uniques.card?.attackBonus = 0
        }
        return prepared
    }

    static func captureCardDamage(
        _ damage: DamageResolutionState,
        outgoingAmount: Int,
        in context: inout BattleState,
    ) {
        guard context.uniques.card?.repeatDamage == true,
              damage.options.capturesCardRepeat, !damage.options.isResolvedCardRepeat,
              let sourceID = damage.sourceActorID,
              isOrdinaryAction(actorID: sourceID, in: context) else { return }
        let options = damage.options.replayingCardDamage(critical: damage.isCritical)
        let request = DamageRequest(
            amount: outgoingAmount,
            target: damage.combatant,
            keyword: damage.damageKeyword,
            sourceActorID: sourceID,
            options: options,
        )
        context.uniques.card?.damageRequests.append(.init(request: request, stackPotency: damage.amount))
    }

    static func captureEnemyBlock(for damage: inout DamageResolutionState, in context: BattleState) {
        guard damage.combatant.role == .enemy, damage.damageKeyword == .stun,
              let sourceID = damage.sourceActorID,
              context.modifiers(for: sourceID).triggers.stunDamageAddsEnemyBlock
        else { return }
        damage.unique.enemyBlock = DefensePoolEngine.blockPoints(in: context.roster.activeEffects(for: damage.combatant))
    }

    static func applyStoredDamage(to damage: inout DamageResolutionState, in context: inout BattleState) {
        damage.remaining = SaturatedArithmetic.saturatingAdd(damage.remaining, damage.unique.enemyBlock)
        damage.remaining = SaturatedArithmetic.saturatingAdd(damage.remaining, damage.options.partnerFirstAttackBonus)
        guard damage.options.isOrdinaryUniqueCardDamage, damage.damageKeyword == .holy,
              let source = damage.partySource(in: context),
              let owner = context.roster.participant(for: source.combatant)
        else { return }
        damage.remaining = SaturatedArithmetic.saturatingAdd(damage.remaining, context.roster[owner].uniques.goldDamage)
        context.roster[owner].uniques.goldDamage = 0
    }

    static func ignoresBlock(for damage: DamageResolutionState, in context: BattleState) -> Bool {
        guard damage.combatant.role == .enemy, let sourceID = damage.sourceActorID else { return false }
        let triggers = context.modifiers(for: sourceID).triggers
        if damage.damageKeyword == .stun, triggers.stunDamageAddsEnemyBlock {
            return true
        }
        return damage.options.isAttackHit && triggers.attacksIgnoreBlockWhileTargetPoisoned && damage.targetStatus.isPoisoned
    }

    static func gainedGold(_ amount: Int, by actor: Combatant, in context: inout BattleState) {
        guard amount > 0,
              let owner = context.roster.participant(for: actor), owner.isPartyMember
        else { return }
        let triggers = context.modifiers(for: actor.id).triggers
        if triggers.goldPreparesHolyCritical {
            context.roster[owner].uniques.holyCriticalReady = true
        }
        if triggers.goldGainedNextHolyDamage {
            context.roster[owner].uniques.goldDamage = SaturatedArithmetic.saturatingAdd(context.roster[owner].uniques.goldDamage, amount)
        }
    }
}
