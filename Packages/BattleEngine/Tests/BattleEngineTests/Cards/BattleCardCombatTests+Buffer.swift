import Testing
import TrinketContent
@testable import BattleEngine

extension BattleCardCombatTests {
    @Test(arguments: [false, true])
    func `recording a transition does not change combat or randomness`(opening: Bool) throws {
        var plain = BattleStateTestFactory.makeBattleWithAbilities(
            heroAbilities: [.slash, .darkPact, .shadowstep],
            companionAbilities: [.block, .heal, .luckPotion],
            enemyMaxHealth: 200,
            appliesFightPacing: true,
        )
        if !opening {
            _ = plain.drawOpeningHand()
            let card = try #require(plain.hand.cards.first)
            _ = try plain.playCard(cardID: card.id)
        }
        var recorded = plain
        let plainResult = opening ? plain.drawOpeningHand() : plain.endTurn()
        let recordedResult = opening
            ? recorded.drawOpeningHand(recordActions: true)
            : recorded.endTurn(recordActions: true)
        #expect(recorded.commandOutput == nil)
        #expect(plain.hand == recorded.hand)
        for owner in [BattleParticipant.hero, .companion, .enemy] {
            #expect(plain.roster[owner] == recorded.roster[owner])
        }
        #expect(plain.goldFlow == recorded.goldFlow)
        #expect(plain.phase == recorded.phase)
        #expect(plainResult.events == recordedResult.events)
        #expect(plain.rng.next() == recorded.rng.next())
    }

    @Test func `draw effects preserve the older buffered cards place in hand`() throws {
        var battle = BattleStateTestFactory.makeBattleWithAbilities(
            heroAbilities: [.apple, .darkPact, .shadowstep],
            companionAbilities: [.block, .heal, .luckPotion],
            appliesFightPacing: true,
        )
        let waiting = BattleCard(id: 4, ability: .heal, owner: .companion)
        battle.hand = BattleHand(
            cards: [
                BattleCard(id: 1, ability: .darkPact, owner: .hero),
                BattleCard(id: 2, ability: .shadowstep, owner: .hero),
                BattleCard(id: 3, ability: .block, owner: .companion),
            ],
            buffer: [waiting],
        )
        battle.nextCardID = 4
        battle.heroDeck = CombatDeck(abilities: [.apple])
        battle.companionDeck = CombatDeck(abilities: [.luckPotion])

        _ = try battle.playCard(cardID: 1)

        #expect(battle.hand.cards.map(\.id) == [2, 3, waiting.id])
        #expect(battle.hand.buffer.map(\.ability.id) == [Ability.apple.id])
        #expect(battle.heroDeck.discarded.map(\.ability.id) == [Ability.darkPact.id])
    }
}
