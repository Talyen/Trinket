import Foundation
import TrinketContent
import TrinketCore

package enum BattleTurnEngine {
    package static func consumeActionSkip(
        for actor: Combatant,
        context: inout BattleState,
    ) async {
        var keyword: Keyword?
        var skippedEffectID: Int?
        var recovered = false

        context.roster.mutateRuntime(for: actor) { runtime in
            guard let index = runtime.activeEffects.firstIndex(where: \.isAwaitingActionSkip) else { return }
            var effect = runtime.activeEffects[index]
            keyword = effect.keyword
            skippedEffectID = effect.id
            let extraSkips = context.additionalControlSkipsByEffectID[effect.id, default: 0]
            if extraSkips > 0 {
                context.additionalControlSkipsByEffectID[effect.id] = extraSkips > 1 ? extraSkips - 1 : nil
                effect.remainingTurns = 0
            } else {
                effect.remainingTurns = BattleTiming.controlStatusLingerTurns
                recovered = true
            }
            runtime.activeEffects[index] = effect
        }

        guard let keyword else {
            recordAction(for: actor, context: &context)
            return
        }

        context.nextEvent(
            kind: .effect(.controlActionSkipped),
            source: .init(actorID: nil, name: keyword.statusName),
            abilityName: keyword.statusName,
            target: actor,
            amount: 0,
            keyword: keyword,
        )

        if actor.role == .enemy, keyword == .freeze {
            for owner in BattleParticipant.party where context.roster[owner].isAlive {
                let amount = context.modifiers(for: context.roster[owner].id).triggers.manaOnFrozenSkip
                context.roster[owner].uniques.frozenSkipMana = SaturatedArithmetic.saturatingAdd(
                    context.roster[owner].uniques.frozenSkipMana,
                    amount,
                )
            }
        }
        if keyword == .stun, recovered {
            applyStunRecoveryReduction(for: actor, context: &context)
        }
        if actor.role == .enemy, keyword == .stun {
            if let skippedEffectID {
                CombatTriggerEngine.afterVigilBellSkip(effectID: skippedEffectID, in: &context)
                if recovered, context.resolution.vigilBellStun?.effectID == skippedEffectID {
                    context.resolution.vigilBellStun = nil
                }
            }
            if recovered, CombatCheckpoint.controlRecovery(actor.id, .stun).allowsContinuation(in: context) {
                await CombatTriggerEngine.afterEnemyStunRecover(in: &context)
            }
        }

        recordAction(for: actor, context: &context)
    }

    private static func applyStunRecoveryReduction(for actor: Combatant, context: inout BattleState) {
        var multiplier = 1.0
        let opponents = BattleActionContext(actor: actor, in: context).opponents(in: context)
        for opponent in opponents where context.roster.runtime(for: opponent)?.isAlive == true {
            let m = context.modifiers(for: opponent.id).triggers.stunnedEnemyNextTurnDamageMultiplier
            if m < 1 {
                multiplier *= m
            }
        }
        guard multiplier < 1 else { return }
        context.roster.mutateRuntime(for: actor) {
            $0.talents.pending.concussionMultiplier = min($0.talents.pending.concussionMultiplier, multiplier)
        }
    }

    package static func performAction(
        ability: Ability,
        actor: Combatant,
        abilityTarget: Combatant,
        origin: DamageOperation.AttackOrigin = .ability,
        context: inout BattleState,
    ) async {
        _ = await resolveAction(
            ability: ability,
            actor: actor,
            abilityTarget: abilityTarget,
            origin: origin,
            entry: .ordinary,
            context: &context,
        )
    }

    /// Synchronous action entry for consumers such as actor-isolated feedback
    /// tests. Construct the executor body here, outside the caller's actor.
    package static func performAction(
        ability: Ability,
        actor: Combatant,
        abilityTarget: Combatant,
        origin: DamageOperation.AttackOrigin = .ability,
        context: inout BattleState,
    ) {
        CombatExecutor.run {
            await performAction(ability: ability, actor: actor, abilityTarget: abilityTarget, origin: origin, context: &context)
        }
    }

    static func performEnemyAction(
        ability: Ability, abilityTarget: Combatant, context: inout BattleState,
    ) async -> Bool {
        await resolveAction(
            ability: ability,
            actor: context.enemy,
            abilityTarget: abilityTarget,
            origin: .ability,
            entry: .enemyTurn,
            context: &context,
        )
    }

    private enum ActionEntry {
        case ordinary, enemyTurn
    }

    private static func resolveAction(
        ability: Ability,
        actor: Combatant,
        abilityTarget: Combatant,
        origin: DamageOperation.AttackOrigin,
        entry: ActionEntry,
        context: inout BattleState,
    ) async -> Bool {
        let action = BattleActionContext(actor: actor, selectedTarget: abilityTarget)
        guard !context.isBattleOver, action.canContinue(in: context) else { return false }
        let previousFeedbackGroup = context.resolution.beginFeedbackGroup(eventID: context.nextEventID + 1)
        defer { context.resolution.feedbackGroupID = previousFeedbackGroup }
        let actionID = context.resolution.beginAction(action, origin: origin)
        defer { context.resolution.endAction() }

        guard BattleAbilityRules.canPayHealthCost(ability, action: action, in: context) else {
            return denyUnaffordableAction(for: actor, context: &context)
        }
        let outcomes = BattleAbilityRules.possibleOutcomes(ability, action: action, in: context)
        let blockCost = outcomes.ability.blockCost
        if blockCost > 0 {
            let balance = DefensePoolEngine.blockPoints(in: context.roster.activeEffects(for: actor))
            guard balance >= blockCost else {
                return denyUnaffordableAction(for: actor, context: &context)
            }
        }
        let resolvedAbility = outcomes.resolve(using: &context.rng)
        let facts = ResolvedActionFacts(original: ability, resolved: resolvedAbility, action: action, origin: origin, in: context)
        let deductedBlock = reserveBlockCost(blockCost, for: actor, context: &context)
        var committed = false
        defer {
            if !committed {
                refundReservedBlock(deductedBlock, for: actor, context: &context)
            }
        }
        if entry == .enemyTurn {
            let actionsBeforeInterception = context.roster.enemy.actionCount
            let interception = await CombatTriggerEngine.beforeEnemyAttack(facts, in: &context)

            guard !interception else {
                if context.roster.enemy.actionCount == actionsBeforeInterception {
                    recordAction(for: actor, context: &context)
                }
                return false
            }
        }
        committed = true
        let repeats = reserveCardRepeat(for: actor, origin: origin, enemyTurn: entry == .enemyTurn, in: &context)
        context.commandOutput?.beginAction(
            id: actionID, actorID: actor.id,
            abilityID: resolvedAbility.id, isAttack: resolvedAbility.dealsCombatDamage, afterEventID: context.nextEventID,
        )
        if blockCost > 0 {
            context.nextEvent(
                kind: .effect(.blockSpent), source: .init(actor),
                abilityID: ability.id, abilityName: ability.name, target: actor, amount: deductedBlock, keyword: .block, origin: .direct,
            )
        }
        _ = context.resolution.prepareAction(facts)
        let checkpoint = CombatCheckpoint.preparedAction(actor.id)
        if checkpoint.allowsContinuation(in: context) {
            UniqueCombatEngine.prepareResolvedAttack(facts, in: &context)
        }
        if actor.role == .enemy, !facts.damageKeywords.isEmpty,
           context.roster.enemy.reactions.weakenNextAttack {
            context.roster.mutateRuntime(for: actor) { $0.reactions.weakenNextAttack = false }
            context.resolution.weakenCurrentAttack()
        }
        await executePreparedAction(facts, repeats: repeats, context: &context)
        return true
    }

    private static func denyUnaffordableAction(for actor: Combatant, context: inout BattleState) -> Bool {
        if actor.role == .enemy {
            recordAction(for: actor, context: &context)
        }
        return false
    }

    private static func reserveBlockCost(_ cost: Int, for actor: Combatant, context: inout BattleState) -> Int {
        guard cost > 0 else { return 0 }
        let balance = DefensePoolEngine.blockPoints(in: context.roster.activeEffects(for: actor))
        DefensePoolEngine.set(balance - cost, on: actor, in: &context)
        return cost
    }

    private static func refundReservedBlock(_ reserved: Int, for actor: Combatant, context: inout BattleState) {
        guard reserved > 0 else { return }
        let remaining = DefensePoolEngine.blockPoints(in: context.roster.activeEffects(for: actor))
        // Restore only the payment, preserving gains from interception reactions.
        DefensePoolEngine.set(SaturatedArithmetic.saturatingAdd(remaining, reserved), on: actor, in: &context)
    }

    private static func executePreparedAction(
        _ facts: ResolvedActionFacts,
        repeats: Bool,
        context: inout BattleState,
    ) async {
        let actor = facts.action.actor
        var resolvedAbility = prepareTalentAction(ability: facts.ability, actor: actor, in: &context)

        await spendManaToEmpowerBurnOrFreezeIfNeeded(for: &resolvedAbility, actor: actor, context: &context)
        if CombatCheckpoint.preparedAction(actor.id).allowsContinuation(in: context) {
            if resolvedAbility.dealsCombatDamage {
                await consumeHemorrhageIfActive(for: actor, in: &context)
            }
        }

        await executePreparedOperations(facts, ability: resolvedAbility, context: &context)
        recordAction(for: actor, context: &context)
        context.commandOutput?.endAction()
        if repeats {
            await repeatPreparedCard(facts, ability: resolvedAbility, context: &context)
        }
    }

    package static func selectedEnemyAbility(for actor: Combatant, turnNumber: Int) -> Ability? {
        let tier = preferredTier(for: turnNumber)
        return actor.abilityLoadout.ability(for: tier)
            ?? actor.abilityLoadout.basic
            ?? actor.abilityLoadout.skill
            ?? actor.abilityLoadout.ultimate
    }

    package static func preferredTier(for turnNumber: Int) -> AbilityTier {
        if turnNumber.isMultiple(of: AbilityTier.ultimate.cadenceTurns) {
            return .ultimate
        }
        if turnNumber.isMultiple(of: AbilityTier.skill.cadenceTurns) {
            return .skill
        }
        return .basic
    }

    private static func recordAction(
        for actor: Combatant,
        context: inout BattleState,
    ) {
        context.actionCount += 1
        context.roster.mutateRuntime(for: actor) { runtime in
            runtime.markActed()
        }
    }
}
