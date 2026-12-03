import TrinketContent
import TrinketCore

package enum UniqueCombatEngine {
    static func isOrdinaryAction(actorID: String, in context: BattleState) -> Bool {
        context.resolution.actionContext?.actor.id == actorID
            && context.resolution.attackOrigin == .ordinaryCard
            && !context.resolution.isAutomaticPlay
            && context.resolution.depth(.draw) == 0
            && context.resolution.depth(.uniqueReaction) == 0
    }

    static func prepareCard(_ card: BattleCard, in context: inout BattleState) -> UniqueBattleState.CardPlay? {
        guard !context.resolution.isAutomaticPlay, context.resolution.depth(.draw) == 0,
              context.resolution.depth(.uniqueReaction) == 0 else { return nil }
        let actor = context.roster[card.owner].combatant
        let triggers = context.modifiers(for: actor.id).triggers
        var owner = context.roster[card.owner].uniques
        owner.turn.cardsPlayed += 1
        var play = UniqueBattleState.CardPlay(owner: card.owner, originalCopyID: card.deckCopyID)
        if triggers.solePhysicalCardBonusPercent > 0,
           !context.hand.cards.contains(where: { other in
               other.owner == card.owner && canDealPhysicalDamage(other.ability)
           }) {
            play.solePhysicalBonus = triggers.solePhysicalCardBonusPercent
        }
        if triggers.secondCardDrawAndDodgePercent > 0, owner.turn.cardsPlayed == 2 {
            owner.turn.wrenflightDodge = triggers.secondCardDrawAndDodgePercent
            play.draws.append("Wrenflight")
        }
        context.roster[card.owner].uniques = owner
        return play
    }

    static func prepareResolvedAttack(_ facts: ResolvedActionFacts, in context: inout BattleState) {
        let actor = facts.action.actor
        guard isOrdinaryAction(actorID: actor.id, in: context), var play = context.uniques.card else { return }
        let triggers = context.modifiers(for: actor.id).triggers
        var owner = context.roster[play.owner].uniques
        defer {
            context.roster[play.owner].uniques = owner
            context.uniques.card = play
        }
        // Support cards preserve the last ordinary attack for The Returning Gale.
        if triggers.thirdCardReturnsToHand, !facts.damageKeywords.isEmpty {
            owner.turn.lastOrdinaryAttackCopyID = play.originalCopyID
        }
        if triggers.dodgeDrawPoisonAndReadyCritical,
           owner.wildheartReady, facts.damageKeywords.contains(.poison) {
            play.guaranteedCritical = true
            owner.wildheartReady = false
        }
        // The Returning Flight returns the first Physical card each turn.
        if triggers.recoverLastAttackCardEachTurn,
           !owner.turn.returnedFlightThisTurn,
           facts.damageKeywords.contains(.physical) {
            owner.turn.returnedFlightThisTurn = true
            play.returnName = play.returnName ?? "The Returning Flight"
        }
        guard !facts.damageKeywords.isEmpty else { return }
        let partner: BattleParticipant = play.owner == .hero ? .companion : .hero
        if !owner.turn.hasAttacked, context.roster[partner].uniques.turn.cardsPlayed > 0 {
            play.attackBonus = triggers.partnerFirstAttackDamage
        }
        owner.turn.hasAttacked = true
    }

    static func finishCardDraws(in context: inout BattleState) {
        guard let play = context.uniques.card else { return }
        let actor = context.roster[play.owner].combatant

        for name in play.draws where !context.isBattleOver {
            CombatTriggerEngine.drawCards(1, for: play.owner, actor: actor, abilityName: name, in: &context)
        }
    }

    static func returnPlayedCard(_ card: BattleCard, in context: inout BattleState) -> ActionEvent? {
        guard let name = context.uniques.card?.returnName,
              !context.isBattleOver,
              BattleCardCombatEngine.canDrawFromDeck(for: card.owner, in: context)
        else { return nil }
        guard BattleCardCombatEngine.recoverCard(
            copyID: card.deckCopyID, owner: card.owner, context: &context,
        ) != nil else { return nil }
        return cardReturnEvent(owner: card.owner, name: name, in: &context)
    }

    static func startTurn(in context: inout BattleState) {
        if !context.uniques.retainedStunByEffectID.isEmpty {
            var activeIDs = Set<Int>()
            for participant in BattleParticipant.allCases {
                for effect in context.roster[participant].activeEffects {
                    activeIDs.insert(effect.id)
                }
            }
            context.uniques.retainedStunByEffectID = context.uniques.retainedStunByEffectID.filter { activeIDs.contains($0.key) }
        }
        for owner in BattleParticipant.party {
            context.roster[owner].uniques.turn = .init()
        }
        context.uniques.pendingBlockAnswerOwners = []
        context.uniques.pendingCounterAttacks = []
        context.uniques.isDrainingOutOfTurnAttacks = false
    }

    private static func cardReturnEvent(
        owner: BattleParticipant,
        name: String,
        in context: inout BattleState,
    ) -> ActionEvent {
        let actor = context.roster[owner].combatant
        return context.nextEvent(
            kind: .effect(.cardsDrawn),
            source: .init(actor),
            abilityName: name,
            target: actor,
            amount: 1,
            keyword: .physical,
        )
    }
}
